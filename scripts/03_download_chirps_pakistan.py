"""Download lossless Pakistan-window monthly cutouts from official CHIRPS v3 COGs."""
from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import yaml
import rasterio

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from climate_domino.data.sources.chirps import download_chirps_cutout


def _download_one(args: tuple[str, tuple[float, float, float, float], str, str, bool]) -> str:
    month, bounds, raw_directory, url_template, force = args
    output = Path(raw_directory) / f"{month}.tif"
    reusable = False
    if output.is_file() and not force:
        try:
            with rasterio.open(output) as dataset:
                reusable = (
                    (dataset.width, dataset.height) == (326, 270)
                    and dataset.crs is not None
                    and dataset.crs.to_epsg() == 4326
                    and dataset.count == 1
                    and dataset.tags().get("source_url")
                    == url_template.format(year=month[:4], month=month[5:])
                )
        except Exception:
            reusable = False
    status = "SKIP" if reusable else "OK"
    try:
        download_chirps_cutout(month, url_template, bounds, output, force or not reusable)
    except Exception as exc:
        raise RuntimeError(f"CHIRPS v3 download failed for {month}: {exc}") from exc
    return f"{status} {month}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-month")
    parser.add_argument("--end-month")
    parser.add_argument("--workers", type=int)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    settings = yaml.safe_load((ROOT / "configs/settings.yaml").read_text(encoding="utf-8"))
    dataset_cfg = yaml.safe_load((ROOT / "configs/datasets.yaml").read_text(encoding="utf-8"))["datasets"]["chirps_v3"]
    region_cfg = yaml.safe_load((ROOT / "configs/regions.yaml").read_text(encoding="utf-8"))["regions"]["pakistan"]
    start = args.start_month or dataset_cfg["first_month"]
    end = args.end_month or dataset_cfg["last_month"]
    months = pd_period_range(start, end)
    raw_directory = ROOT / dataset_cfg["raw_directory"]
    raw_directory.mkdir(parents=True, exist_ok=True)
    bounds = tuple(float(value) for value in region_cfg["subset_bounds_wgs84"])
    workers = args.workers or int(settings["download_workers"])
    if workers < 1:
        parser.error("--workers must be a positive integer")
    url_template = dataset_cfg["download_url_template"]
    tasks = [(month, bounds, str(raw_directory), url_template, args.force) for month in months]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_download_one, task) for task in tasks]
        for future in as_completed(futures):
            print(future.result())
    return 0


def pd_period_range(start: str, end: str) -> list[str]:
    """Return inclusive configured calendar months without relying on pandas."""
    first = datetime.strptime(start, "%Y-%m")
    last = datetime.strptime(end, "%Y-%m")
    if first > last:
        raise ValueError("CHIRPS start month must not follow end month")
    dates: list[str] = []
    year, month = first.year, first.month
    while (year, month) <= (last.year, last.month):
        dates.append(f"{year:04d}-{month:02d}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return dates


if __name__ == "__main__":
    raise SystemExit(main())
