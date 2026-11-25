"""CHIRPS v3 monthly cutouts and regional summaries."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
import shapefile
from rasterio.features import geometry_mask
from rasterio.windows import Window, from_bounds
from shapely.geometry import shape
from shapely.ops import unary_union


def download_chirps_cutout(
    month: str,
    url_template: str,
    bounds: tuple[float, float, float, float],
    output_path: Path,
    force: bool = False,
) -> Path:
    """Download a lossless CHIRPS monthly COG window to the raw-data zone."""
    if output_path.is_file() and not force:
        return output_path
    year, month_num = month.split("-")
    source_url = url_template.format(year=year, month=month_num)
    remote_path = "/vsicurl/" + source_url
    with rasterio.Env(
        GDAL_HTTP_HEADERS="User-Agent: climate-domino-research/0.1",
        GDAL_HTTP_TIMEOUT=60,
        GDAL_HTTP_MAX_RETRY=2,
    ):
        with rasterio.open(remote_path) as source:
            if source.crs.to_epsg() != 4326 or not np.isclose(source.transform.a, 0.05):
                raise ValueError("CHIRPS COG does not match expected EPSG:4326 0.05-degree grid")
            raw_window = from_bounds(*bounds, transform=source.transform)
            rounded = Window(
                round(raw_window.col_off), round(raw_window.row_off),
                round(raw_window.width), round(raw_window.height),
            )
            if not np.allclose(
                [raw_window.col_off, raw_window.row_off, raw_window.width, raw_window.height],
                [rounded.col_off, rounded.row_off, rounded.width, rounded.height],
                atol=1e-6,
            ):
                raise ValueError(f"Configured CHIRPS bounds do not align to source grid: {bounds}")
            data = source.read(1, window=rounded)
            transform = source.window_transform(rounded)
            profile = source.profile.copy()
            profile.update(
                driver="GTiff", width=data.shape[1], height=data.shape[0],
                transform=transform, compress="deflate", predictor=3, nodata=-9999.0,
            )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(output_path, "w", **profile) as target:
        target.write(data, 1)
        target.update_tags(
            source_url=source_url,
            source_product="CHIRPS v3.0 monthly global COG",
            acquired_utc=datetime.now(timezone.utc).isoformat(),
            extraction="lossless raster-window subset; source pixel values unchanged",
            bbox_wgs84=",".join(map(str, bounds)),
            units="mm/month",
        )
    return output_path


def pakistan_region_geometries(boundary_zip: Path, region_config: dict) -> dict[str, object]:
    """Read Natural Earth admin-1 shapes for Pakistan, returning exact region polygons."""
    reader = shapefile.Reader(str(boundary_zip), encoding="utf-8")
    fields = [field[0] for field in reader.fields[1:]]
    admin_field = region_config["boundary_admin_field"]
    name_field = "name_en"
    features: list[tuple[str, object]] = []
    for record, geometry in zip(reader.records(), reader.shapes()):
        attributes = dict(zip(fields, record))
        if attributes.get(admin_field) == region_config["boundary_admin_value"]:
            name = str(attributes.get(name_field, "")).strip()
            if not name:
                raise ValueError("Natural Earth Pakistan admin-1 record has no English name")
            features.append((name, shape(geometry.__geo_interface__)))
    reader.close()
    if not features:
        raise ValueError("No Pakistan polygons found in the configured Natural Earth file")
    geometries: dict[str, object] = {"Pakistan": unary_union([g for _, g in features])}
    for region, selected_names in region_config["subregions"].items():
        selected = [geometry for name, geometry in features if name in selected_names]
        if len(selected) != len(selected_names):
            missing = sorted(set(selected_names) - {name for name, _ in features})
            raise ValueError(f"Natural Earth boundary names missing for {region}: {missing}")
        geometries[region] = unary_union(selected)
    return geometries


def aggregate_chirps_cutout(
    cutout_path: Path, regions: dict[str, object], date: str
) -> pd.DataFrame:
    """Calculate area-weighted regional monthly rainfall (mm/month) at 0.05 degrees."""
    with rasterio.open(cutout_path) as dataset:
        values = dataset.read(1).astype(np.float64)
        nodata = dataset.nodata if dataset.nodata is not None else -9999.0
        valid = np.isfinite(values) & (values != nodata) & (values >= 0)
        row_indices = np.arange(dataset.height)
        latitudes = dataset.transform.f + (row_indices + 0.5) * dataset.transform.e
        area_weights = np.cos(np.deg2rad(latitudes))[:, None]
        rows: list[dict[str, object]] = []
        for name, geometry in regions.items():
            inside = geometry_mask(
                [geometry.__geo_interface__],
                out_shape=values.shape,
                transform=dataset.transform,
                invert=True,
                all_touched=False,
            )
            selected = inside & valid
            if not selected.any():
                raise ValueError(f"No valid CHIRPS cells found for region {name} in {date}")
            weights = np.broadcast_to(area_weights, values.shape)[selected]
            rows.append({
                "date": pd.Timestamp(f"{date}-01"),
                "region": name,
                "rainfall_mm": float(np.average(values[selected], weights=weights)),
                "n_valid_cells": int(selected.sum()),
                "n_region_cells": int(inside.sum()),
                "missing_pct": float(100 * (inside & ~valid).sum() / inside.sum()),
                "unit": "mm/month",
                "frequency": "monthly",
            })
    return pd.DataFrame(rows).sort_values("region").reset_index(drop=True)
