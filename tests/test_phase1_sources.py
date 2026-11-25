from pathlib import Path

import pandas as pd
import yaml

from climate_domino.data.sources.faostat import parse_crops
from climate_domino.data.sources.hadisst import parse_hadsst_nino34, validate_gzip
from climate_domino.data.sources.noaa import parse_monthly_nino34, parse_oni, parse_roni
from climate_domino.data.sources.pbs import (
    extract_pbs_monthly_review_food_cpi,
    parse_pbs_annexure_xlsx,
    parse_pbs_inflation_chart,
    parse_pbs_monthly_food_cpi_csv,
)
from climate_domino.data.sources.sbp import (parse_easydata_rates, parse_sbp_monthly_fx,
    parse_hosted_exchange_validation, parse_hosted_inflation_export)
from climate_domino.data.sources.worldbank import parse_global_inflation, parse_pink_sheet
from climate_domino.config import load_settings
from pipelines.s01_ingest import check as ingest_check

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"


def _monthly_unique(frame: pd.DataFrame) -> None:
    assert isinstance(frame.index, pd.DatetimeIndex)
    assert frame.index.is_monotonic_increasing
    assert not frame.index.has_duplicates
    assert frame.index.to_period("M").is_unique


def test_noaa_enso_contracts_and_known_events() -> None:
    roni = parse_roni(RAW / "NOAA-RONI.ascii.txt")
    oni = parse_oni(RAW / "NOAA-ONI.ascii.txt")
    nino = parse_monthly_nino34(RAW / "NOAA-detrend-nino34.ascii.txt")
    for frame in (roni, oni, nino):
        _monthly_unique(frame)
        assert frame.notna().any(axis=1).all()
    assert roni.index.min() == pd.Timestamp("1950-01-01")
    assert roni.index.max() == pd.Timestamp("2026-09-01")
    # RONI's warm/cold event checks validate documented episodes, not causal claims.
    assert roni.loc["2015-12":"2016-02", "roni"].mean() > 1.0
    assert roni.loc["2010-12":"2011-02", "roni"].mean() < -0.5
    assert roni.loc["2021-12":"2022-02", "roni"].mean() < -0.5


def test_world_bank_contracts() -> None:
    prices = parse_pink_sheet(RAW / "WorldBank-CMO-Historical-Data-Monthly.xlsx")
    _monthly_unique(prices)
    assert prices.index.min() == pd.Timestamp("1960-01-01")
    assert prices.index.max() == pd.Timestamp("2026-10-01")
    assert {"Wheat, US SRW", "Rice, Thai 5%", "Maize", "Soybeans", "Crude oil, Brent"}.issubset(prices.columns)
    tables = parse_global_inflation(RAW / "WorldBank-Inflation-data.xlsx")
    assert set(tables) == {"hcpi_m", "fcpi_m", "hcpi_a", "fcpi_a"}
    for key in ("hcpi_m", "fcpi_m"):
        table = tables[key]
        assert {"Country Code", "period", "value"}.issubset(table.columns)
        assert table.index.min() == pd.Timestamp("1970-01-01")
        assert table.index.max() == pd.Timestamp("2025-03-01")


def test_pbs_contracts_and_faostat_structure() -> None:
    chart = parse_pbs_inflation_chart(RAW / "PBS-price-statistics.html")
    _monthly_unique(chart)
    assert chart.index.min() == pd.Timestamp("2024-02-01")
    assert chart.index.max() == pd.Timestamp("2026-10-01")
    annex = parse_pbs_annexure_xlsx(RAW / "PBS-CPI-Annexure-Oct-2026.xlsx")
    assert set(("item", "unit", "city", "price_pkr")).issubset(annex.columns)
    assert annex.index.nunique() == 1 and annex.index[0] == pd.Timestamp("2026-10-01")
    crops = parse_crops(RAW / "FAOSTAT-Production-Crops-Livestock-Normalized.zip")
    assert {"Area", "Item", "Element", "Year", "Unit", "Value"}.issubset(crops.columns)
    assert crops["Year"].max() == 2024
    requested = {"Wheat", "Rice", "Maize", "Soybeans", "Sugar cane", "Seed cotton"}
    assert requested.intersection(set(crops["Item"].dropna()))


def test_long_sst_contracts() -> None:
    assert validate_gzip(RAW / "HadISST_sst.nc.gz")
    nino = parse_hadsst_nino34(RAW / "HadSST.4.2.0.0_median.nc")
    _monthly_unique(nino)
    assert nino.index.min() == pd.Timestamp("1850-01-01")
    assert nino.index.max() == pd.Timestamp("2026-10-01")
    assert nino["nino34_hadsst"].isna().sum() > 0  # preserved source gaps; no imputation


def test_user_supplied_sbp_export_and_pbs_pdf() -> None:
    rates = parse_easydata_rates(RAW / "manual/SBP-EasyData-Policy-Rates.csv")
    target = rates[rates["series_key"].eq("TS_GP_IR_SIRPR_AH.SBPOL0030")]
    assert len(rates) == 194 and len(target) == 40
    assert target["date"].min() == pd.Timestamp("2015-05-25")
    assert target["date"].max() == pd.Timestamp("2026-10-26")
    assert target["unit"].eq("Percent").all()
    from pypdf import PdfReader
    pdf = PdfReader(RAW / "manual/SPI_Monthly_Prices_Annex_Feb_2025.pdf")
    assert len(pdf.pages) == 1
    text = pdf.pages[0].extract_text(extraction_mode="layout")
    assert "Average Monthly Prices of 51 Essential Items for the month of February 2025" in text
    assert len([line for line in text.splitlines() if line.lstrip().startswith(tuple(f"{n} " for n in range(1, 52)))]) >= 51


def test_sbp_monthly_fx_and_hosted_validation() -> None:
    official = parse_sbp_monthly_fx(RAW / "SBP-IBF_Arch.xls")
    assert len(official) == 838
    assert official.index.min() == pd.Timestamp("1957-01-01")
    assert official.index.max() == pd.Timestamp("2026-10-01")
    assert official["pkr_per_usd"].between(0, 1000).all()
    hosted = parse_hosted_exchange_validation(RAW / "EconomyOfPakistan-exchange-rates.csv")
    overlap = official.join(hosted["USD"], how="inner")
    assert len(overlap) == 70
    # The hosted validation CSV rounds to two decimal places; it should agree within half a cent.
    assert (overlap["pkr_per_usd"] - overlap["USD"]).abs().max() < 0.0051
    inflation = parse_hosted_inflation_export(RAW / "EconomyOfPakistan-inflation.csv")
    assert len(inflation) == 558
    assert inflation["date"].min() == pd.Timestamp("2021-09-01")
    assert inflation["date"].max() == pd.Timestamp("2026-10-01")
    assert {"national_cpi", "urban_food", "rural_food"}.issubset(inflation["series"])


def test_chirps_pakistan_cutout_and_region_contract() -> None:
    import rasterio

    from climate_domino.data.sources.chirps import aggregate_chirps_cutout, pakistan_region_geometries

    cfg = yaml.safe_load((ROOT / "configs/regions.yaml").read_text(encoding="utf-8"))["regions"]["pakistan"]
    raw_cutout = RAW / "chirps_v3_pakistan/2026-10.tif"
    with rasterio.open(raw_cutout) as ds:
        assert ds.crs.to_epsg() == 4326
        assert ds.width == 326 and ds.height == 270
        assert ds.nodata == -9999.0
        assert ds.tags()["source_product"] == "CHIRPS v3.0 monthly global COG"
        assert ds.tags()["units"] == "mm/month"
    geometries = pakistan_region_geometries(RAW / cfg["source_boundary"], cfg)
    rain = aggregate_chirps_cutout(raw_cutout, geometries, "2026-10")
    assert len(rain) == 8
    assert rain["region"].is_unique
    assert rain["date"].eq(pd.Timestamp("2026-10-01")).all()
    assert rain["rainfall_mm"].ge(0).all()
    assert rain["missing_pct"].eq(0).all()
    assert {"Pakistan", "Punjab", "Sindh", "Balochistan", "Khyber_Pakhtunkhwa"}.issubset(set(rain["region"]))


def test_pbs_monthly_food_cpi_extension_and_wb_overlap() -> None:
    cpi = parse_pbs_monthly_food_cpi_csv(RAW / "manual/pakistan_monthly_food_cpi.csv")
    idx_rows = cpi[cpi["series"] == "ncpi_food_and_non_alcoholic_beverages_index"].sort_values("date")
    yoy_rows = cpi[cpi["series"] == "ncpi_food_and_non_alcoholic_beverages_yoy_pct"].sort_values("date")
    assert len(idx_rows) == 19 and len(yoy_rows) == 19
    assert idx_rows["date"].min() == pd.Timestamp("2025-04-01")
    assert idx_rows["date"].max() == pd.Timestamp("2026-10-01")

    reviews_dir = RAW / "manual/pbs_monthly_reviews"
    review_files = {p.name[:7]: p for p in reviews_dir.iterdir() if p.is_file()}
    assert len(review_files) == 19
    for _, row in idx_rows.iterrows():
        ym = row["date"].strftime("%Y-%m")
        extracted = extract_pbs_monthly_review_food_cpi(review_files[ym])
        assert abs(extracted["index"] - row["value"]) < 1e-6
        yoy_val = yoy_rows.loc[yoy_rows["date"] == row["date"], "value"].iloc[0]
        assert abs(extracted["yoy_pct"] - yoy_val) < 1e-6

    # Verify definition compatibility at the 2025-03 splice point with World Bank fcpi_m (PAK)
    apr_2025 = extract_pbs_monthly_review_food_cpi(review_files["2025-04"])
    wb_fcpi = parse_global_inflation(RAW / "WorldBank-Inflation-data.xlsx")["fcpi_m"]
    wb_mar_2025 = wb_fcpi.loc[wb_fcpi["Country Code"] == "PAK"].loc[pd.Timestamp("2025-03-01"), "value"]
    assert abs(apr_2025["prev_index"] - float(wb_mar_2025)) < 0.01


def test_gpcc_ingest_gate_and_regional_contract() -> None:
    from climate_domino.data.sources.chirps import pakistan_region_geometries
    from climate_domino.data.sources.gpcc import aggregate_gpcc_regions, parse_gpcc_pakistan_grid

    settings = load_settings(ROOT)
    assert ingest_check(settings)

    gpcc_cfg = settings.datasets["gpcc_v2025"]
    region_cfg = settings.regions["pakistan"]
    nc_paths = sorted((ROOT / gpcc_cfg["raw_directory"]).glob("*.nc.gz"))
    assert len(nc_paths) == 29

    ds = parse_gpcc_pakistan_grid(nc_paths, tuple(float(v) for v in region_cfg["subset_bounds_wgs84"]))
    times = pd.DatetimeIndex(ds["time"].values)
    assert times.min() == pd.Timestamp("1981-01-01")
    assert times.max() == pd.Timestamp("2026-08-01")
    assert len(times) == 548

    geometries = pakistan_region_geometries(RAW / region_cfg["source_boundary"], region_cfg)
    rain = aggregate_gpcc_regions(ds, geometries)
    assert len(rain) == 548 * 8
    assert not rain.duplicated(["date", "region"]).any()
    assert {"Pakistan", "Punjab", "Sindh", "Balochistan", "Khyber_Pakhtunkhwa", "Islamabad"}.issubset(set(rain["region"]))
    assert rain["rainfall_mm"].dropna().ge(0).all()
    assert rain["rainfall_infill_mm"].dropna().ge(0).all()
    assert rain["unit"].eq("mm/month").all()
    assert rain["frequency"].eq("monthly").all()
