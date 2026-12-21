"""
Download missing CHIRPS v3 monthly rasters, cropped to the SAME Pakistan window
as the files already in OUT_DIR (326 x 270, 1 band, EPSG:4326).

Install once:   pip install rasterio requests numpy
Test 1 file:    python download_chirps.py --test
Run everything: python download_chirps.py

Nothing is estimated. A month that cannot be downloaded or fails a check is
skipped and written to chirps_log.csv.
"""
import argparse, csv, glob, os, sys, tempfile, time
from datetime import date

import numpy as np
import rasterio
import requests
from rasterio.windows import from_bounds, Window

OUT_DIR = r"D:\climate-domino\data\raw\chirps_v3_pakistan"
LOG = os.path.join(OUT_DIR, "chirps_log.csv")
START, END = (1981, 1), (2026, 10)
EXPECT_SHAPE = (270, 326)

# Third-party guides use this layout. Confirm in your browser at
# https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/ and edit if different.
BASE = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/"
NAME = "chirps-v3.0.{y}.{m:02d}.tif"

HEADERS = {"User-Agent": "Mozilla/5.0 (research download; contact: you@example.com)"}


def months():
    y, m = START
    while (y, m) <= END:
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def template_info():
    files = sorted(glob.glob(os.path.join(OUT_DIR, "????-??.tif")))
    if not files:
        sys.exit("No existing YYYY-MM.tif in OUT_DIR to copy the window from.")
    with rasterio.open(files[0]) as t:
        info = dict(bounds=t.bounds, transform=t.transform, crs=t.crs,
                    dtype=t.dtypes[0], nodata=t.nodata, shape=(t.height, t.width),
                    count=t.count, profile=t.profile)
    if info["shape"] != EXPECT_SHAPE or info["count"] != 1:
        sys.exit(f"Template {files[0]} is {info['shape']} / {info['count']} band, "
                 f"expected {EXPECT_SHAPE} / 1 band.")
    return info


def crop_to_template(src, tpl):
    """Read the exact template window from an open raster. No resampling."""
    if src.crs is None or src.crs.to_epsg() != 4326:
        raise ValueError(f"source CRS is {src.crs}")
    if abs(src.res[0] - tpl["transform"].a) > 1e-9:
        raise ValueError(f"source resolution {src.res} != template")
    win = from_bounds(*tpl["bounds"], transform=src.transform)
    col, row = round(win.col_off), round(win.row_off)
    win = Window(col, row, tpl["shape"][1], tpl["shape"][0])
    # the window must sit on the source pixel grid, otherwise a shift would occur
    if abs(win.col_off - from_bounds(*tpl["bounds"], transform=src.transform).col_off) > 1e-3 or \
       abs(win.row_off - from_bounds(*tpl["bounds"], transform=src.transform).row_off) > 1e-3:
        raise ValueError("template window is not aligned to the source grid")
    data = src.read(1, window=win)
    new_tf = src.window_transform(win)
    if not all(abs(a - b) < 1e-9 for a, b in zip(tuple(new_tf)[:6], tuple(tpl["transform"])[:6])):
        raise ValueError("cropped transform differs from template transform")
    return data, new_tf


def write_tif(path, data, tf, tpl, src_nodata):
    prof = tpl["profile"].copy()
    prof.update(driver="GTiff", height=data.shape[0], width=data.shape[1], count=1,
                dtype=str(data.dtype), transform=tf, crs="EPSG:4326",
                nodata=src_nodata if src_nodata is not None else tpl["nodata"])
    for k in ("blockxsize", "blockysize", "tiled"):
        prof.pop(k, None)
    tmp = path + ".part"
    with rasterio.open(tmp, "w", **prof) as dst:
        dst.write(data, 1)
    os.replace(tmp, path)


def fetch_month(y, m, tpl):
    url = BASE + NAME.format(y=y, m=m)
    # 1) try reading only the window over HTTP range requests
    try:
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                          CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
                          GDAL_HTTP_USERAGENT=HEADERS["User-Agent"]):
            with rasterio.open("/vsicurl/" + url) as src:
                data, tf = crop_to_template(src, tpl)
                return url, data, tf, src.nodata, "vsicurl"
    except Exception as e1:
        err1 = str(e1)
    # 2) fall back to downloading the whole file
    r = requests.get(url, headers=HEADERS, stream=True, timeout=120)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code} (vsicurl said: {err1[:80]})")
    with tempfile.NamedTemporaryFile(suffix=".tif", delete=False) as f:
        for chunk in r.iter_content(1 << 20):
            f.write(chunk)
        tmp = f.name
    try:
        with rasterio.open(tmp) as src:
            data, tf = crop_to_template(src, tpl)
            return url, data, tf, src.nodata, "download"
    finally:
        os.remove(tmp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="only fetch the first missing month")
    ap.add_argument("--sleep", type=float, default=0.5)
    a = ap.parse_args()

    tpl = template_info()
    os.makedirs(OUT_DIR, exist_ok=True)
    new_log = not os.path.exists(LOG)
    logf = open(LOG, "a", newline="", encoding="utf-8")
    log = csv.writer(logf)
    if new_log:
        log.writerow(["month", "url", "status", "note", "date"])

    todo = [(y, m) for y, m in months()
            if not os.path.exists(os.path.join(OUT_DIR, f"{y}-{m:02d}.tif"))]
    print(f"{len(todo)} months missing.")
    done = bad = 0
    for y, m in todo:
        out = os.path.join(OUT_DIR, f"{y}-{m:02d}.tif")
        try:
            url, data, tf, nd, how = fetch_month(y, m, tpl)
            if data.shape != EXPECT_SHAPE:
                raise ValueError(f"shape {data.shape}")
            if np.all(data == (nd if nd is not None else -9999)):
                raise ValueError("window is all nodata")
            write_tif(out, data, tf, tpl, nd)
            log.writerow([f"{y}-{m:02d}", url, "ok", how, date.today()])
            done += 1
            print("ok  ", y, m, how)
        except Exception as e:
            log.writerow([f"{y}-{m:02d}", BASE + NAME.format(y=y, m=m), "FAILED", str(e)[:200], date.today()])
            bad += 1
            print("FAIL", y, m, str(e)[:100])
        logf.flush()
        if a.test:
            break
        time.sleep(a.sleep)
    print(f"done={done} failed={bad}. Log: {LOG}")


if __name__ == "__main__":
    main()
