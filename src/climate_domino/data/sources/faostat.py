"""FAOSTAT bulk archive helpers."""
from pathlib import Path
import zipfile
import pandas as pd

def parse_crops(raw_path: Path) -> pd.DataFrame:
    """Load FAOSTAT QCL normalized crop rows from the immutable ZIP file."""
    with zipfile.ZipFile(raw_path) as archive:
        candidates = [n for n in archive.namelist() if n.lower().endswith(".csv") and "normalized" in n.lower()]
        if not candidates: candidates = [n for n in archive.namelist() if n.lower().endswith(".csv") and "data" in n.lower()]
        if len(candidates) != 1: raise ValueError(f"Expected one FAOSTAT data CSV, found {candidates}")
        with archive.open(candidates[0]) as stream:
            frame = pd.read_csv(stream, encoding="utf-8-sig", low_memory=False)
    required = {"Area", "Item", "Element", "Year", "Unit", "Value"}
    if not required.issubset(frame.columns): raise ValueError(f"FAOSTAT columns missing: {sorted(required-frame.columns)}")
    return frame
