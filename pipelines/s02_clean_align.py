"""Pipeline stage s02_clean_align: clean and align raw sources into data/interim/."""
from __future__ import annotations

from climate_domino.data.align import run_clean_align

INPUTS: tuple[str, ...] = (
    "data/raw/gpcc_v2025",
    "data/raw/NaturalEarth-10m-admin1-states-provinces.zip",
    "data/raw/NOAA-RONI.ascii.txt",
    "data/raw/NOAA-ONI.ascii.txt",
    "data/raw/NOAA-detrend-nino34.ascii.txt",
    "data/raw/HadSST.4.2.0.0_median.nc",
    "data/raw/WorldBank-CMO-Historical-Data-Monthly.xlsx",
    "data/raw/WorldBank-Inflation-data.xlsx",
    "data/raw/PBS-price-statistics.html",
    "data/raw/SBP-IBF_Arch.xls",
    "data/raw/manual/SBP-EasyData-Policy-Rates.csv",
    "data/raw/manual/pakistan_monthly_food_cpi.csv",
    "data/raw/FAOSTAT-Production-Crops-Livestock-Normalized.zip",
)
OUTPUTS: tuple[str, ...] = (
    "data/interim/gpcc_pakistan_monthly.csv",
    "data/interim/enso_monthly.csv",
    "data/interim/worldbank_commodities_monthly.csv",
    "data/interim/pakistan_macro_monthly.csv",
    "data/interim/crops_annual.csv",
    "data/interim/pakistan_floods_events.csv",
)


def run(settings) -> None:
    """Run cleaning and alignment to produce interim datasets."""
    run_clean_align(settings)


def check(settings) -> bool:
    """Verify all expected interim aligned outputs exist and are non-empty."""
    return all((settings.root / rel).is_file() and (settings.root / rel).stat().st_size > 0 for rel in OUTPUTS)
