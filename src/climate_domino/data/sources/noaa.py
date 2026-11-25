"""NOAA CPC ENSO index parsers; source values are three-month seasons or monthly anomalies."""
from pathlib import Path
import pandas as pd

_SEASON_CENTER_MONTH = {"DJF": 1, "JFM": 2, "FMA": 3, "MAM": 4, "AMJ": 5, "MJJ": 6, "JJA": 7, "JAS": 8, "ASO": 9, "SON": 10, "OND": 11, "NDJ": 12}

def _read_table(path: Path, names: list[str]) -> pd.DataFrame:
    frame = pd.read_csv(path, sep=r"\s+", skiprows=1, names=names, engine="python")
    return frame

def parse_roni(path: Path) -> pd.DataFrame:
    """Return season-centered monthly RONI values in degrees Celsius."""
    frame = _read_table(path, ["season", "year", "roni"])
    frame["month"] = frame["season"].map(_SEASON_CENTER_MONTH)
    if frame["month"].isna().any(): raise ValueError("Unexpected NOAA RONI season label")
    frame["date"] = pd.to_datetime(dict(year=frame["year"], month=frame["month"], day=1))
    out = frame.set_index("date")[["roni"]].sort_index()
    if out.index.has_duplicates: raise ValueError("RONI has duplicate season-center dates")
    return out

def parse_oni(path: Path) -> pd.DataFrame:
    """Return NOAA ONI seasonal anomaly in degrees Celsius, indexed by season center."""
    frame = _read_table(path, ["season", "year", "total_sst", "oni"])
    frame["month"] = frame["season"].map(_SEASON_CENTER_MONTH)
    if frame["month"].isna().any(): raise ValueError("Unexpected NOAA ONI season label")
    frame["date"] = pd.to_datetime(dict(year=frame["year"], month=frame["month"], day=1))
    out = frame.set_index("date")[["oni"]].sort_index()
    if out.index.has_duplicates: raise ValueError("ONI has duplicate season-center dates")
    return out

def parse_monthly_nino34(path: Path) -> pd.DataFrame:
    """Return NOAA detrended monthly Niño 3.4 anomalies in degrees Celsius."""
    frame = _read_table(path, ["year", "month", "total_sst", "climatology", "nino34"])
    frame["date"] = pd.to_datetime(dict(year=frame["year"], month=frame["month"], day=1))
    return frame.set_index("date")[["nino34"]].sort_index()
