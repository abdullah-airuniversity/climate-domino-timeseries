"""HadISST archive metadata checks. Spatial extraction is implemented with xarray in the feature stage."""
from pathlib import Path
import gzip
import numpy as np
import pandas as pd
import xarray as xr

def validate_gzip(raw_path: Path) -> bool:
    with gzip.open(raw_path, "rb") as stream:
        magic = stream.read(4)
    return magic in {b"CDF\x01", b"CDF\x02", b"CDF\x05"} or magic.startswith(b"\x89HDF")


def parse_hadsst_nino34(raw_path: Path) -> pd.DataFrame:
    """Area-weight monthly SST anomalies over Niño 3.4 (5S-5N, 170W-120W), K."""
    with xr.open_dataset(raw_path) as ds:
        if "tos" not in ds or not {"latitude", "longitude", "time"}.issubset(ds.coords):
            raise ValueError("Unexpected HadSST NetCDF schema; expected tos/time/latitude/longitude")
        lon = ds.longitude % 360
        field = ds["tos"].assign_coords(longitude=lon)
        region = field.where(
            (field.latitude >= -5) & (field.latitude <= 5)
            & (field.longitude >= 190) & (field.longitude <= 240), drop=True
        )
        if region.sizes.get("latitude", 0) == 0 or region.sizes.get("longitude", 0) == 0:
            raise ValueError("HadSST grid does not cover Niño 3.4 box")
        weights = np.cos(np.deg2rad(region.latitude))
        values = region.weighted(weights).mean(("latitude", "longitude"), skipna=True)
        out = values.to_dataframe(name="nino34_hadsst")[ ["nino34_hadsst"] ]
    out.index = pd.DatetimeIndex(out.index).to_period("M").to_timestamp()
    out.index.name = "date"
    if out.index.has_duplicates or not out.index.is_monotonic_increasing:
        raise ValueError("HadSST Niño 3.4 series has invalid monthly dates")
    return out
