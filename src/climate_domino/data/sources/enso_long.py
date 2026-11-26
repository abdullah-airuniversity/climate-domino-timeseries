"""Historical monthly NOAA PSL Niño 3.4 and NCEI proxy parsers."""
from __future__ import annotations
from pathlib import Path
import pandas as pd

def parse_noaa_long_nino34(path: Path, missing_sentinel: float) -> pd.DataFrame:
    """Parse NOAA PSL HadISST-based monthly Niño 3.4 anomalies [°C]."""
    rows=[]
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        parts=line.split()
        if len(parts)!=13 or not parts[0].isdigit() or len(parts[0])!=4:
            continue
        year=int(parts[0])
        vals=[float(x) for x in parts[1:]]
        for month,value in enumerate(vals,1):
            rows.append((pd.Timestamp(year,month,1),float("nan") if value==missing_sentinel else value))
    if not rows:
        raise ValueError("No NOAA PSL annual rows found")
    out=pd.DataFrame(rows,columns=["date","nino34_c"]).set_index("date").sort_index()
    if out.index.has_duplicates or not out.index.is_monotonic_increasing:
        raise ValueError("NOAA PSL Niño 3.4 dates must be unique and ordered")
    return out

def parse_stahle_soi_proxy(path: Path) -> pd.DataFrame:
    """Parse NOAA NCEI annual DJF SOI reconstruction [index units]."""
    rows=[]; in_data=False
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.strip().startswith("# Data:"):
            in_data=True; continue
        if not in_data or not line.strip() or line.lstrip().startswith("#"):
            continue
        parts=line.split()
        if parts[0].lower()=="age":
            continue
        if len(parts)<2:
            continue
        try:
            year=int(parts[0])
            value=float("nan") if parts[1].upper()=="NA" else float(parts[1])
        except ValueError:
            continue
        rows.append((year,value))
    if not rows:
        raise ValueError("No NOAA NCEI proxy rows found")
    out=pd.DataFrame(rows,columns=["year","soi_proxy"]).set_index("year").sort_index()
    if out.index.has_duplicates or not out.index.is_monotonic_increasing:
        raise ValueError("NOAA NCEI proxy years must be unique and ordered")
    return out
