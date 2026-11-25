"""State Bank of Pakistan EasyData export parsers."""
from pathlib import Path
import pandas as pd


def parse_easydata_rates(raw_path: Path) -> pd.DataFrame:
    """Parse an EasyData rates export, preserving irregular observation dates.

    Values are percentages and observations are as-needed events; do not expand to monthly.
    """
    raw = pd.read_csv(raw_path)
    required = {"Dataset Name", "Observation Date", "Series Key", "Series Display Name",
                "Observation Value", "Unit", "Observation Status"}
    if not required.issubset(raw.columns):
        raise ValueError(f"EasyData export missing required columns: {sorted(required - set(raw.columns))}")
    raw["date"] = pd.to_datetime(raw["Observation Date"], format="%d-%b-%Y", errors="raise")
    out = raw.rename(columns={"Series Key": "series_key", "Series name": "series",
        "Observation Value": "value", "Unit": "unit", "Observation Status": "status"})
    out["frequency"] = "as-needed"
    out = out[["date", "series_key", "series", "value", "unit", "frequency", "status"]]
    out["value"] = pd.to_numeric(out["value"], errors="raise")
    if out.duplicated(["series_key", "date"]).any():
        raise ValueError("EasyData export has duplicate series/date observations")
    if not out["unit"].eq("Percent").all():
        raise ValueError("Unexpected unit in policy-rate export")
    return out.sort_values(["series_key", "date"]).reset_index(drop=True)


def parse_sbp_monthly_fx(raw_path: Path) -> pd.DataFrame:
    """Parse SBP's monthly average PKR per USD (the U.S. Dollar column), PKR/USD.

    Earlier historical rows are multi-month period summaries and are deliberately omitted;
    only rows with a literal month and year are returned.
    """
    raw = pd.read_excel(raw_path, sheet_name="Monthly Avg. Ex. Rates in PKR", header=None, engine="xlrd")
    headers = raw.iloc[8].astype(str).str.strip()
    candidates = [i for i, value in enumerate(headers) if value == "U.S. Dollar"]
    if not candidates:
        raise ValueError("SBP workbook has no U.S. Dollar column")
    usd_col = candidates[0]
    body = raw.iloc[9:].copy()
    labels = body.iloc[:, 0].astype(str).str.strip()
    years = pd.to_numeric(body.iloc[:, 1], errors="coerce")
    is_month = labels.str.fullmatch(r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)(?:uary|ruary|ch|il|e|y|ust|tember|ober|ember)?", case=False) & years.notna()
    body = body.loc[is_month]
    month_year = body.iloc[:, 0].astype(str).str.strip().str[:3] + " " + body.iloc[:, 1].astype(int).astype(str)
    dates = pd.to_datetime(month_year, format="%b %Y", errors="raise")
    values = pd.to_numeric(body.iloc[:, usd_col], errors="coerce")
    out = pd.DataFrame({"pkr_per_usd": values.to_numpy(), "unit": "PKR per USD", "frequency": "monthly"}, index=dates)
    out.index.name = "date"
    out = out.sort_index()
    if out.index.has_duplicates or out.isna().any(axis=None):
        raise ValueError("SBP monthly exchange-rate observations contain duplicates or missing values")
    if not out["pkr_per_usd"].between(0, 10000).all():
        raise ValueError("SBP exchange rates fall outside the plausible PKR/USD range")
    return out


def parse_hosted_inflation_export(raw_path: Path) -> pd.DataFrame:
    """Parse a documented third-party-hosted copy of source-attributed PBS/SBP inflation data.

    The file carries publisher series and source-evidence fields; values are monthly percent
    changes, not index levels. It is retained as a separate source, not merged silently.
    """
    raw = pd.read_csv(raw_path)
    required = {"series", "date", "observationDate", "value", "unit", "sourceStatus", "evidence"}
    if not required.issubset(raw.columns):
        raise ValueError(f"Inflation export missing provenance/value columns: {sorted(required - set(raw.columns))}")
    raw["date"] = pd.to_datetime(raw["date"], format="%Y-%m", errors="raise")
    raw["value"] = pd.to_numeric(raw["value"], errors="coerce")
    if not raw["unit"].str.casefold().eq("percent").all() or raw.duplicated(["series", "date"]).any():
        raise ValueError("Inflation export has unexpected units or duplicate series/months")
    if raw["value"].isna().any():
        raise ValueError("Inflation export contains missing values; inspect source file before use")
    return raw.sort_values(["series", "date"]).reset_index(drop=True)


def parse_hosted_exchange_validation(raw_path: Path) -> pd.DataFrame:
    """Parse a third-party-hosted SBP-attributed exchange-rate series for cross-check only."""
    raw = pd.read_csv(raw_path)
    required = {"date", "unit", "status", "evidence", "USD"}
    if not required.issubset(raw.columns):
        raise ValueError(f"Exchange validation export lacks required provenance: {sorted(required - set(raw.columns))}")
    raw["date"] = pd.to_datetime(raw["date"], format="%Y-%m", errors="raise")
    raw["USD"] = pd.to_numeric(raw["USD"], errors="raise")
    if raw["date"].duplicated().any() or raw["USD"].isna().any() or not raw["unit"].eq("PKR per currency unit").all():
        raise ValueError("Exchange validation export has missing/duplicate dates or unexpected units")
    out = raw.set_index("date")[["USD", "unit", "status", "evidence"]].sort_index()
    out.index.name = "date"
    return out
