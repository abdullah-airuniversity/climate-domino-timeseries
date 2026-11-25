"""Pipeline stage s03_features: engineer SPI, anomalies, ENSO, lunar, and price features."""
from __future__ import annotations

from climate_domino.features.build import run_features

INPUTS: tuple[str, ...] = (
    "data/interim/gpcc_pakistan_monthly.csv",
    "data/interim/enso_monthly.csv",
    "data/interim/worldbank_commodities_monthly.csv",
    "data/interim/pakistan_macro_monthly.csv",
    "data/interim/crops_annual.csv",
    "data/interim/pakistan_floods_events.csv",
)
OUTPUTS: tuple[str, ...] = (
    "data/processed/monthly_master.parquet",
    "data/processed/annual_master.parquet",
    "data/processed/pakistan_rainfall_spi_monthly.parquet",
)


def run(settings) -> None:
    """Run feature engineering to produce processed analysis-ready tables."""
    run_features(settings)


def check(settings) -> bool:
    """Verify all expected processed feature tables exist and are non-empty."""
    return all((settings.root / rel).is_file() and (settings.root / rel).stat().st_size > 0 for rel in OUTPUTS)
