"""GPCC Precipitation Analysis Monthly v2025 (0.5-degree) acquisition and regional parser."""
from __future__ import annotations

import gzip
import hashlib
import os
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
import requests
import xarray as xr
from rasterio.features import geometry_mask
from affine import Affine

GRID_RESOLUTION_DEG = 0.5


def gpcc_package_specs(dataset_cfg: dict) -> list[tuple[str, str, str]]:
    """Return (nc_gz_filename, md5_filename, label) tuples for the configured GPCC span."""
    specs: list[tuple[str, str, str]] = []
    for span in dataset_cfg["multiyear_packages"]:
        specs.append((
            f"gpcc_precipitation_analysis_monthly_{span}_v2025_050.nc.gz",
            f"readme_md5_{span}_v2025_050.txt",
            span.replace("_", "-"),
        ))
    monthly_periods = pd.period_range(
        dataset_cfg["monthly_first_month"], dataset_cfg["last_month"], freq="M"
    )
    for period in monthly_periods:
        tag = f"{period.year:04d}_{period.month:02d}"
        specs.append((
            f"gpcc_precipitation_analysis_monthly_{tag}_v2025_050.nc.gz",
            f"readme_md5_{tag}_v2025_050.txt",
            str(period),
        ))
    return specs


def verify_gpcc_md5(nc_path: Path, md5_path: Path) -> str:
    """Verify a GPCC .nc.gz archive against its official DWD MD5 sidecar."""
    tokens = md5_path.read_text(encoding="utf-8").strip().split()
    if not tokens:
        raise ValueError(f"Empty MD5 sidecar: {md5_path}")
    expected = tokens[0].lower()
    if len(expected) != 32:
        raise ValueError(f"Malformed MD5 sidecar {md5_path}: {tokens[0]!r}")
    digest = hashlib.md5()
    with nc_path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    actual = digest.hexdigest().lower()
    if actual != expected:
        raise ValueError(f"MD5 mismatch for {nc_path.name}: expected {expected}, got {actual}")
    return actual


def _download_file(url: str, target: Path, timeout: tuple[int, int] = (15, 60), retries: int = 20) -> None:
    tmp = target.with_name(target.name + ".part")
    curl_bin = shutil.which("curl.exe") or shutil.which("curl")
    if curl_bin:
        cmd = [
            curl_bin, "-4", "-fsSL",
            "--connect-timeout", str(timeout[0]),
            "--speed-limit", "2000", "--speed-time", "15",
            "--max-time", "120",
            "-C", "-", "-o", str(tmp), url,
        ]
        last_exc: Exception | None = None
        for attempt in range(1, retries + 1):
            try:
                subprocess.run(cmd, check=True)
                os.replace(tmp, target)
                return
            except Exception as exc:
                last_exc = exc
                if attempt < retries:
                    time.sleep(2)
        raise RuntimeError(f"Failed to download {url} after {retries} attempts: {last_exc}") from last_exc
    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            with requests.get(
                url,
                stream=True,
                timeout=timeout,
                headers={"User-Agent": "climate-domino-research/0.1", "Accept-Encoding": "identity"},
            ) as resp:
                resp.raise_for_status()
                with tmp.open("wb") as handle:
                    for chunk in resp.iter_content(65536):
                        if chunk:
                            handle.write(chunk)
            os.replace(tmp, target)
            return
        except Exception as exc:
            last_exc = exc
            tmp.unlink(missing_ok=True)
            if attempt < retries:
                time.sleep(2 * attempt)
    raise RuntimeError(f"Failed to download {url} after {retries} attempts: {last_exc}") from last_exc


def _download_one_package(base_url: str, output_dir: Path, nc_name: str, md5_name: str, force: bool) -> Path:
    nc_path = output_dir / nc_name
    md5_path = output_dir / md5_name
    if not md5_path.is_file() or force:
        _download_file(base_url + md5_name, md5_path, timeout=(15, 30))
    reusable = False
    if nc_path.is_file() and not force:
        try:
            verify_gpcc_md5(nc_path, md5_path)
            reusable = True
        except ValueError:
            reusable = False
    if not reusable:
        _download_file(base_url + nc_name, nc_path, timeout=(15, 60))
        verify_gpcc_md5(nc_path, md5_path)
    print(f"OK {nc_name} ({nc_path.stat().st_size} bytes)", flush=True)
    return nc_path


def download_gpcc_archive(
    dataset_cfg: dict,
    output_dir: Path,
    force: bool = False,
    workers: int = 4,
) -> list[Path]:
    """Download and MD5-verify all configured GPCC v2025 0.5-degree packages."""
    output_dir.mkdir(parents=True, exist_ok=True)
    base_url = dataset_cfg["archive_base_url"].rstrip("/") + "/"
    specs = gpcc_package_specs(dataset_cfg)
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = [
            pool.submit(_download_one_package, base_url, output_dir, nc_name, md5_name, force)
            for nc_name, md5_name, _ in specs
        ]
        return [future.result() for future in futures]


def _open_gpcc_subset(nc_gz_path: Path, bounds: tuple[float, float, float, float]) -> xr.Dataset:
    """Decompress one .nc.gz package, validate its grid/units, and subset to bounds."""
    min_lon, min_lat, max_lon, max_lat = bounds
    with gzip.open(nc_gz_path, "rb") as gz_in:
        with tempfile.NamedTemporaryFile(suffix=".nc", delete=False) as tmp:
            for chunk in iter(lambda: gz_in.read(1 << 20), b""):
                tmp.write(chunk)
            tmp_path = Path(tmp.name)
    try:
        with xr.open_dataset(tmp_path) as ds:
            lons = ds["lon"].values.astype(np.float64)
            lats = ds["lat"].values.astype(np.float64)
            lon_diffs = np.abs(np.diff(lons))
            lat_diffs = np.abs(np.diff(lats))
            if not (np.allclose(lon_diffs, GRID_RESOLUTION_DEG, atol=1e-6) and np.allclose(lat_diffs, GRID_RESOLUTION_DEG, atol=1e-6)):
                raise ValueError(f"Unexpected GPCC grid spacing in {nc_gz_path.name}")
            for required_var in ("precip", "precip_infill", "gauge", "gauge_int"):
                if required_var not in ds:
                    raise ValueError(f"Missing variable {required_var!r} in {nc_gz_path.name}")
            if ds["precip"].attrs.get("units") != "mm/month":
                raise ValueError(f"Unexpected precip units in {nc_gz_path.name}: {ds['precip'].attrs.get('units')!r}")
            if ds["precip_infill"].attrs.get("units") != "mm/month":
                raise ValueError(f"Unexpected precip_infill units in {nc_gz_path.name}: {ds['precip_infill'].attrs.get('units')!r}")
            # Pad by half a grid cell so boundary-touching cells are included
            lat_slice = slice(max_lat + GRID_RESOLUTION_DEG, min_lat - GRID_RESOLUTION_DEG) if lats[0] > lats[-1] else slice(min_lat - GRID_RESOLUTION_DEG, max_lat + GRID_RESOLUTION_DEG)
            sub = ds[["precip", "precip_infill", "gauge", "gauge_int"]].sel(
                lon=slice(min_lon - GRID_RESOLUTION_DEG, max_lon + GRID_RESOLUTION_DEG),
                lat=lat_slice,
            ).load()
        return sub
    finally:
        tmp_path.unlink(missing_ok=True)


def parse_gpcc_pakistan_grid(
    nc_gz_paths: Iterable[Path],
    bounds: tuple[float, float, float, float],
) -> xr.Dataset:
    """Load, validate, and concatenate GPCC v2025 subsets across all packages."""
    subsets = [_open_gpcc_subset(Path(p), bounds) for p in sorted(nc_gz_paths)]
    if not subsets:
        raise ValueError("No GPCC archive files provided")
    combined = xr.concat(subsets, dim="time").sortby("time")
    times = pd.DatetimeIndex(combined["time"].values)
    if times.has_duplicates or times.to_period("M").has_duplicates:
        raise ValueError("GPCC combined dataset contains duplicate monthly timestamps")
    precip_vals = combined["precip"].values
    valid_precip = precip_vals[np.isfinite(precip_vals)]
    if valid_precip.size == 0 or (valid_precip < 0).any() or (valid_precip > 10000).any():
        raise ValueError("GPCC precip contains implausible or empty values over Pakistan window")
    return combined


def aggregate_gpcc_regions(
    ds: xr.Dataset,
    regions: dict[str, object],
) -> pd.DataFrame:
    """Compute cos(lat) area-weighted regional rainfall (mm/month) and gauge metadata.

    Uses cell-center polygon containment (`all_touched=False`); for small polygons
    that contain zero 0.5-degree cell centers (e.g., Islamabad), falls back to
    `all_touched=True` so all configured regions are represented without inventing data.
    """
    lons = ds["lon"].values.astype(np.float64)
    lats = ds["lat"].values.astype(np.float64)
    if lats[0] < lats[-1]:
        ds = ds.sortby("lat", ascending=False)
        lats = ds["lat"].values.astype(np.float64)
    # Construct the north-up grid transform directly. rasterio.transform.from_origin
    # uses deprecated Affine multiplication in the pinned rasterio release.
    transform = Affine(
        GRID_RESOLUTION_DEG,
        0.0,
        float(lons[0]) - GRID_RESOLUTION_DEG / 2.0,
        0.0,
        -GRID_RESOLUTION_DEG,
        float(lats[0]) + GRID_RESOLUTION_DEG / 2.0,
    )
    shape_hw = (len(lats), len(lons))
    area_weights = np.broadcast_to(np.cos(np.deg2rad(lats))[:, None], shape_hw)

    region_masks: dict[str, np.ndarray] = {}
    for name, geom in regions.items():
        mask = geometry_mask(
            [geom.__geo_interface__],
            out_shape=shape_hw,
            transform=transform,
            invert=True,
            all_touched=False,
        )
        if not mask.any():
            mask = geometry_mask(
                [geom.__geo_interface__],
                out_shape=shape_hw,
                transform=transform,
                invert=True,
                all_touched=True,
            )
        if not mask.any():
            raise ValueError(f"No GPCC 0.5-degree cells intersect region {name}")
        region_masks[name] = mask

    precip_all = ds["precip"].values.astype(np.float64)
    infill_all = ds["precip_infill"].values.astype(np.float64)
    gauge_all = ds["gauge"].values.astype(np.float64)
    times = pd.DatetimeIndex(ds["time"].values)

    rows: list[dict[str, object]] = []
    for t_idx, ts in enumerate(times):
        month_date = pd.Timestamp(ts.year, ts.month, 1)
        p_grid = precip_all[t_idx]
        i_grid = infill_all[t_idx]
        g_grid = gauge_all[t_idx]
        valid_p = np.isfinite(p_grid) & (p_grid >= 0)
        valid_i = np.isfinite(i_grid) & (i_grid >= 0)
        for name, mask in region_masks.items():
            n_region = int(mask.sum())
            sel_p = mask & valid_p
            n_valid = int(sel_p.sum())
            missing_pct = 100.0 * (n_region - n_valid) / n_region
            rainfall_mm = float(np.average(p_grid[sel_p], weights=area_weights[sel_p])) if n_valid > 0 else np.nan

            sel_i = mask & valid_i
            rainfall_infill_mm = float(np.average(i_grid[sel_i], weights=area_weights[sel_i])) if sel_i.any() else np.nan

            sel_g = mask & np.isfinite(g_grid) & (g_grid >= 0)
            gauge_mean = float(g_grid[sel_g].mean()) if sel_g.any() else np.nan
            gauge_sum = float(g_grid[sel_g].sum()) if sel_g.any() else np.nan

            rows.append({
                "date": month_date,
                "region": name,
                "rainfall_mm": rainfall_mm,
                "rainfall_infill_mm": rainfall_infill_mm,
                "gauge_mean": gauge_mean,
                "gauge_sum": gauge_sum,
                "n_valid_cells": n_valid,
                "n_region_cells": n_region,
                "missing_pct": missing_pct,
                "unit": "mm/month",
                "frequency": "monthly",
            })
    return pd.DataFrame(rows).sort_values(["date", "region"]).reset_index(drop=True)


def aggregate_gpcc_global_boxes(
    nc_gz_paths: Iterable[Path],
    region_config: dict[str, dict[str, object]],
) -> pd.DataFrame:
    """Extract area-weighted GPCC rainfall for configured lon/lat boxes.

    The boxes are analysis regions, not administrative or crop-area boundaries.
    Output rainfall is in mm/month with observed land-cell coverage retained.
    """
    rows: list[dict[str, object]] = []
    paths = sorted(Path(path) for path in nc_gz_paths)
    if not paths or not region_config:
        raise ValueError("global GPCC extraction requires archives and configured regions")
    for archive in paths:
        with gzip.open(archive, "rb") as source, tempfile.NamedTemporaryFile(suffix=".nc", delete=False) as target:
            shutil.copyfileobj(source, target)
            temp_path = Path(target.name)
        try:
            with xr.open_dataset(temp_path) as ds:
                if ds["precip"].attrs.get("units") != "mm/month":
                    raise ValueError(f"Unexpected GPCC units in {archive.name}")
                lon = ds.lon.values.astype(float)
                lat = ds.lat.values.astype(float)
                times = pd.DatetimeIndex(ds.time.values)
                for name, definition in region_config.items():
                    min_lon, min_lat, max_lon, max_lat = map(float, definition["bounds"])
                    lon_ix = np.flatnonzero((lon >= min_lon) & (lon <= max_lon))
                    lat_ix = np.flatnonzero((lat >= min_lat) & (lat <= max_lat))
                    if not len(lon_ix) or not len(lat_ix):
                        raise ValueError(f"Configured box for {name} has no GPCC grid centers")
                    values = ds["precip"].isel(lon=lon_ix, lat=lat_ix).load().values.astype(float)
                    lat_weights = np.cos(np.deg2rad(lat[lat_ix]))[:, None]
                    land_mask = np.isfinite(values).any(axis=0)
                    n_land = int(land_mask.sum())
                    if n_land == 0:
                        raise ValueError(f"No observed GPCC land cells within {name} box")
                    for i, time in enumerate(times):
                        grid = values[i]
                        valid = land_mask & np.isfinite(grid) & (grid >= 0)
                        n_valid = int(valid.sum())
                        rain = float(np.average(grid[valid], weights=np.broadcast_to(lat_weights, grid.shape)[valid])) if n_valid else np.nan
                        rows.append({"date": pd.Timestamp(time.year, time.month, 1), "region": name,
                                     "rainfall_mm": rain, "n_land_cells": n_land, "n_valid_cells": n_valid,
                                     "coverage_pct": 100.0 * n_valid / n_land if n_land else np.nan,
                                     "unit": "mm/month", "frequency": "monthly",
                                     "source_archive": archive.name})
        finally:
            temp_path.unlink(missing_ok=True)
    output = pd.DataFrame(rows).sort_values(["region", "date"]).reset_index(drop=True)
    if output.duplicated(["region", "date"]).any():
        raise ValueError("global GPCC extraction contains duplicate region-months")
    return output
