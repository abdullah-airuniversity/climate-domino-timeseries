"""World Bank commodity and inflation workbook readers."""
from pathlib import Path
import re
import pandas as pd

def parse_pink_sheet(path: Path) -> pd.DataFrame:
    """Return monthly nominal USD prices with source commodity names as columns."""
    raw = pd.read_excel(path, sheet_name="Monthly Prices", header=None, engine="openpyxl")
    header = raw.iloc[4].tolist()
    rows = raw.iloc[6:].copy()
    names = [str(v).strip() if v is not None else "period" for v in header]
    rows.columns = names
    period_col = names[0]
    periods = rows[period_col].astype(str).str.extract(r"^(\d{4})M(\d{2})$")
    valid = periods[0].notna()
    rows = rows.loc[valid].copy()
    periods = periods.loc[valid]
    rows.index = pd.to_datetime(periods[0] + "-" + periods[1] + "-01")
    rows.index.name = "date"
    rows = rows.drop(columns=[period_col])
    for col in rows.columns:
        rows[col] = pd.to_numeric(rows[col].replace("�", pd.NA), errors="coerce")
    if rows.index.has_duplicates: raise ValueError("World Bank Pink Sheet has duplicate months")
    return rows.sort_index()

def parse_inflation_sheet(path: Path, sheet_name: str) -> pd.DataFrame:
    """Convert one World Bank inflation workbook sheet from wide monthly/annual to tidy long form."""
    raw = pd.read_excel(path, sheet_name=sheet_name, engine="openpyxl")
    date_columns = [c for c in raw.columns if re.fullmatch(r"\d{6}", str(c)) or re.fullmatch(r"\d{4}", str(c))]
    id_columns = [c for c in raw.columns if c not in date_columns]
    long = raw.melt(id_vars=id_columns, value_vars=date_columns, var_name="period", value_name="value")
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    long["period"] = long["period"].astype(str)
    monthly = long["period"].str.len().eq(6)
    long["date"] = pd.NaT
    long.loc[monthly, "date"] = pd.to_datetime(long.loc[monthly, "period"], format="%Y%m")
    annual = ~monthly
    long.loc[annual, "date"] = pd.to_datetime(long.loc[annual, "period"] + "1231", format="%Y%m%d")
    # Preserve explicit source gaps in the panel; downstream alignment must decide how to handle them.
    long = long.set_index("date").sort_index()
    return long

def parse_global_inflation(path: Path) -> dict[str, pd.DataFrame]:
    """Load monthly and annual headline/food inflation source sheets to tidy tables."""
    sheets = ("hcpi_m", "fcpi_m", "hcpi_a", "fcpi_a")
    return {name: parse_inflation_sheet(path, name) for name in sheets}
