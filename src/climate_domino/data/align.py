"""Phase 2 cleaning and temporal/spatial alignment into data/interim/."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from climate_domino.config import Settings
from climate_domino.data.sources.chirps import pakistan_region_geometries
from climate_domino.data.sources.faostat import parse_crops
from climate_domino.data.sources.gpcc import aggregate_gpcc_regions, parse_gpcc_pakistan_grid
from climate_domino.data.sources.hadisst import parse_hadsst_nino34
from climate_domino.data.sources.noaa import parse_monthly_nino34, parse_oni, parse_roni
from climate_domino.data.sources.pbs import (
    parse_pbs_inflation_chart,
    parse_pbs_monthly_food_cpi_csv,
)
from climate_domino.data.sources.sbp import parse_easydata_rates, parse_sbp_monthly_fx
from climate_domino.data.sources.worldbank import parse_global_inflation, parse_pink_sheet

FLOOD_EVENTS: list[tuple[int, str, str, str]] = [
    (2010, "2010-08-01", "2010 Indus Basin mega-floods", "NDMA / PMD FFD annual flood record"),
    (2022, "2022-08-01", "2022 Pakistan monsoon floods", "NDMA / PMD FFD annual flood record"),
    (2025, "2025-08-01", "2025 monsoon flood season", "NDMA / PMD FFD annual flood record"),
]


def build_gpcc_regional_monthly(settings: Settings) -> pd.DataFrame:
    """Aggregate GPCC v2025 0.5-degree global grids to Pakistan regions."""
    gpcc_cfg = settings.datasets["gpcc_v2025"]
    region_cfg = settings.regions["pakistan"]
    nc_paths = sorted((settings.root / gpcc_cfg["raw_directory"]).glob("*.nc.gz"))
    bounds = tuple(float(v) for v in region_cfg["subset_bounds_wgs84"])
    ds = parse_gpcc_pakistan_grid(nc_paths, bounds)
    geometries = pakistan_region_geometries(
        settings.path("raw") / region_cfg["source_boundary"], region_cfg
    )
    out = aggregate_gpcc_regions(ds, geometries)
    out["date"] = pd.to_datetime(out["date"]).dt.strftime("%Y-%m-%d")
    return out


def build_enso_monthly(settings: Settings) -> pd.DataFrame:
    """Align NOAA RONI/ONI/Nino3.4 and HadSST4 Nino3.4 on monthly dates."""
    raw = settings.path("raw")
    roni = parse_roni(raw / "NOAA-RONI.ascii.txt")
    oni = parse_oni(raw / "NOAA-ONI.ascii.txt")
    nino = parse_monthly_nino34(raw / "NOAA-detrend-nino34.ascii.txt")
    hadsst = parse_hadsst_nino34(raw / "HadSST.4.2.0.0_median.nc")
    merged = roni.join(oni, how="outer").join(nino, how="outer").join(hadsst, how="outer")
    merged = merged.sort_index()
    merged.index.name = "date"
    out = merged.reset_index()
    out["date"] = pd.to_datetime(out["date"]).dt.strftime("%Y-%m-%d")
    return out


def build_commodities_monthly(settings: Settings) -> pd.DataFrame:
    """Extract key monthly global commodity prices from World Bank Pink Sheet."""
    raw = settings.path("raw")
    prices = parse_pink_sheet(raw / "WorldBank-CMO-Historical-Data-Monthly.xlsx")
    selected = {
        "Wheat, US SRW": "wheat_usd_mt",
        "Rice, Thai 5%": "rice_usd_mt",
        "Maize": "maize_usd_mt",
        "Soybeans": "soybeans_usd_mt",
        "Sugar, world": "sugar_usd_kg",
        "Crude oil, Brent": "brent_oil_usd_bbl",
    }
    missing = [col for col in selected if col not in prices.columns]
    if missing:
        raise ValueError(f"Missing expected Pink Sheet columns: {missing}")
    out = prices[list(selected)].rename(columns=selected).sort_index()
    out = out.reset_index()
    out["date"] = pd.to_datetime(out["date"]).dt.strftime("%Y-%m-%d")
    return out


def build_pakistan_macro_monthly(settings: Settings) -> pd.DataFrame:
    """Align World Bank Pakistan CPI, PBS Food CPI extension, PBS chart, SBP FX, and Policy Rate."""
    raw = settings.path("raw")
    wb = parse_global_inflation(raw / "WorldBank-Inflation-data.xlsx")
    wb_fcpi = wb["fcpi_m"].loc[wb["fcpi_m"]["Country Code"] == "PAK", ["value"]].rename(
        columns={"value": "wb_food_cpi_index"}
    )
    wb_hcpi = wb["hcpi_m"].loc[wb["hcpi_m"]["Country Code"] == "PAK", ["value"]].rename(
        columns={"value": "wb_headline_cpi_index"}
    )

    pbs_food = parse_pbs_monthly_food_cpi_csv(raw / "manual/pakistan_monthly_food_cpi.csv")
    pbs_idx = (
        pbs_food[pbs_food["series"] == "ncpi_food_and_non_alcoholic_beverages_index"]
        .set_index("date")[["value"]]
        .rename(columns={"value": "pbs_food_cpi_index"})
    )
    pbs_yoy = (
        pbs_food[pbs_food["series"] == "ncpi_food_and_non_alcoholic_beverages_yoy_pct"]
        .set_index("date")[["value"]]
        .rename(columns={"value": "pbs_food_cpi_yoy_pct"})
    )
    pbs_chart = parse_pbs_inflation_chart(raw / "PBS-price-statistics.html").rename(
        columns={"cpi_mom_pct": "pbs_headline_mom_pct", "cpi_yoy_pct": "pbs_headline_yoy_pct"}
    )
    fx = parse_sbp_monthly_fx(raw / "SBP-IBF_Arch.xls")[["pkr_per_usd"]]

    # Map irregular SBP policy target rate decisions to monthly end-of-month carry-forward state
    rates = parse_easydata_rates(raw / "manual/SBP-EasyData-Policy-Rates.csv")
    target = rates[rates["series_key"] == "TS_GP_IR_SIRPR_AH.SBPOL0030"].copy()
    target["month"] = target["date"].dt.to_period("M").dt.to_timestamp()
    monthly_rate = (
        target.sort_values("date")
        .groupby("month")
        .agg(policy_rate_pct=("value", "last"), policy_rate_changed=("value", lambda s: True))
    )

    panel = (
        wb_hcpi.join(wb_fcpi, how="outer")
        .join(pbs_idx, how="outer")
        .join(pbs_yoy, how="outer")
        .join(pbs_chart, how="outer")
        .join(fx, how="outer")
        .join(monthly_rate, how="outer")
        .sort_index()
    )
    # Forward-fill irregular policy rate decisions only from first decision onward
    first_rate_dt = monthly_rate.index.min()
    rate_mask = panel.index >= first_rate_dt
    panel.loc[rate_mask, "policy_rate_pct"] = panel.loc[rate_mask, "policy_rate_pct"].ffill()
    panel["policy_rate_changed"] = panel["policy_rate_changed"].eq(True)

    # Explicit combined Food CPI index with visible source transition (no silent splicing)
    panel["food_cpi_index"] = panel["wb_food_cpi_index"].combine_first(panel["pbs_food_cpi_index"])
    panel["food_cpi_source"] = pd.NA
    panel.loc[panel["wb_food_cpi_index"].notna(), "food_cpi_source"] = "WorldBank_fcpi_m"
    panel.loc[panel["pbs_food_cpi_index"].notna(), "food_cpi_source"] = "PBS_Monthly_Review_NCPI"

    panel["food_cpi_yoy_pct"] = panel["food_cpi_index"].pct_change(12, fill_method=None) * 100.0
    panel.loc[panel["pbs_food_cpi_yoy_pct"].notna(), "food_cpi_yoy_pct"] = panel.loc[
        panel["pbs_food_cpi_yoy_pct"].notna(), "pbs_food_cpi_yoy_pct"
    ]
    panel.index.name = "date"
    out = panel.reset_index()
    out["date"] = pd.to_datetime(out["date"]).dt.strftime("%Y-%m-%d")
    return out


def build_crops_annual(settings: Settings) -> pd.DataFrame:
    """Filter FAOSTAT QCL normalized crops to configured items for Pakistan and World."""
    crops_cfg = yaml.safe_load((settings.root / "configs/crops.yaml").read_text(encoding="utf-8"))["crops"]
    code_to_name = {int(c["faostat_item_code"]): str(c["name"]) for c in crops_cfg}
    raw_df = parse_crops(settings.path("raw") / "FAOSTAT-Production-Crops-Livestock-Normalized.zip")
    sub = raw_df[
        raw_df["Area"].isin(["Pakistan", "World"])
        & raw_df["Item Code"].isin(list(code_to_name))
        & raw_df["Element"].isin(["Area harvested", "Yield", "Production"])
    ].copy()
    sub["crop"] = sub["Item Code"].map(code_to_name)
    out = sub[["Year", "Area", "crop", "Item Code", "Item", "Element", "Unit", "Value"]].rename(
        columns={
            "Year": "year",
            "Area": "area",
            "Item Code": "faostat_item_code",
            "Item": "faostat_item_name",
            "Element": "element",
            "Unit": "unit",
            "Value": "value",
        }
    )
    return out.sort_values(["area", "crop", "element", "year"]).reset_index(drop=True)


def build_flood_events(settings: Settings) -> pd.DataFrame:
    """Build annual Pakistan major flood-event indicator table (1981-2026)."""
    years = list(range(1981, 2027))
    event_map = {y: (dt, name, src) for y, dt, name, src in FLOOD_EVENTS}
    rows = []
    for y in years:
        if y in event_map:
            dt, name, src = event_map[y]
            rows.append({"year": y, "date": dt, "flood_dummy": 1, "event_name": name, "source": src})
        else:
            rows.append({"year": y, "date": f"{y}-08-01", "flood_dummy": 0, "event_name": "none_major", "source": "NDMA / PMD FFD annual flood record"})
    return pd.DataFrame(rows)


def run_clean_align(settings: Settings) -> dict[str, Path]:
    """Execute all s02_clean_align builders and write interim CSV tables."""
    interim = settings.path("interim")
    interim.mkdir(parents=True, exist_ok=True)
    outputs = {
        "gpcc_pakistan_monthly": (interim / "gpcc_pakistan_monthly.csv", build_gpcc_regional_monthly(settings)),
        "enso_monthly": (interim / "enso_monthly.csv", build_enso_monthly(settings)),
        "worldbank_commodities_monthly": (interim / "worldbank_commodities_monthly.csv", build_commodities_monthly(settings)),
        "pakistan_macro_monthly": (interim / "pakistan_macro_monthly.csv", build_pakistan_macro_monthly(settings)),
        "crops_annual": (interim / "crops_annual.csv", build_crops_annual(settings)),
        "pakistan_floods_events": (interim / "pakistan_floods_events.csv", build_flood_events(settings)),
    }
    written: dict[str, Path] = {}
    for key, (path, df) in outputs.items():
        df.to_csv(path, index=False, encoding="utf-8")
        written[key] = path
    return written
