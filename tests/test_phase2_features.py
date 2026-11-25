from pathlib import Path
import re

import numpy as np
import pandas as pd

from climate_domino.config import load_settings
from pipelines.s02_clean_align import check as align_check
from pipelines.s03_features import check as features_check

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"


def test_phase2_stage_checks_pass() -> None:
    settings = load_settings(ROOT)
    assert align_check(settings)
    assert features_check(settings)


def test_gpcc_and_spi_features_contract() -> None:
    df = pd.read_parquet(PROCESSED / "pakistan_rainfall_spi_monthly.parquet")
    df["date"] = pd.to_datetime(df["date"])
    assert len(df) == 548 * 8
    assert not df.duplicated(["date", "region"]).any()
    assert {"rainfall_mm", "rainfall_infill_mm", "rain_anom_mm", "spi_1", "spi_3", "spi_6", "spi_12"}.issubset(df.columns)

    pak = df[df["region"] == "Pakistan"].sort_values("date")
    base = pak[(pak["date"].dt.year >= 1981) & (pak["date"].dt.year <= 2010)]
    for scale in (1, 3, 6, 12):
        vals = base[f"spi_{scale}"].dropna()
        assert len(vals) >= 348
        assert abs(vals.mean()) < 0.25
        assert 0.75 < vals.std() < 1.25
        assert pak[f"spi_{scale}"].dropna().between(-4.0, 4.0).all()


def test_pakistan_macro_source_transition_and_policy_rate_rule() -> None:
    macro = pd.read_csv(INTERIM / "pakistan_macro_monthly.csv")
    macro["date"] = pd.to_datetime(macro["date"])
    assert not macro["date"].duplicated().any()
    assert macro["date"].is_monotonic_increasing

    food = macro[macro["date"] >= pd.Timestamp("2008-07-01")]
    assert food["food_cpi_index"].notna().all()
    assert (food.loc[food["date"] <= pd.Timestamp("2025-03-01"), "food_cpi_source"] == "WorldBank_fcpi_m").all()
    assert (food.loc[food["date"] >= pd.Timestamp("2025-04-01"), "food_cpi_source"] == "PBS_Monthly_Review_NCPI").all()

    assert macro.loc[macro["date"] < pd.Timestamp("2015-05-01"), "policy_rate_pct"].isna().all()
    assert macro.loc[macro["date"] >= pd.Timestamp("2015-05-01"), "policy_rate_pct"].notna().all()


def test_crops_and_master_panel_contracts() -> None:
    crops = pd.read_parquet(PROCESSED / "annual_master.parquet")
    assert set(crops["area"]) == {"Pakistan", "World"}
    assert set(crops["crop"]) == {"wheat", "rice", "maize", "soybean", "sugarcane", "cotton"}
    assert crops[crops["year"] <= 1963]["yield_anom_pct"].isna().all()
    assert crops[crops["year"] >= 1970]["yield_anom_pct"].notna().any()
    assert {"flood_dummy", "pakistan_annual_rain_mm", "annual_mean_roni"}.issubset(crops.columns)

    panel = pd.read_parquet(PROCESSED / "monthly_master.parquet")
    panel["date"] = pd.to_datetime(panel["date"])
    assert len(panel) == 550
    assert panel["date"].min() == pd.Timestamp("1981-01-01")
    assert panel["date"].max() == pd.Timestamp("2026-10-01")
    assert not panel["date"].duplicated().any()
    assert {"El_Nino", "La_Nina", "Neutral"}.issubset(set(panel["enso_phase"].dropna()))
    assert np.allclose(panel["lunar_sin"] ** 2 + panel["lunar_cos"] ** 2, 1.0, atol=1e-9)
    assert {"rain_mm_punjab", "spi_3_sindh", "food_cpi_source"}.issubset(panel.columns)
    for dt_str in ("2010-08-01", "2022-08-01", "2025-08-01"):
        assert panel.loc[panel["date"] == pd.Timestamp(dt_str), "flood_dummy"].iloc[0] == 1.0


def _documented_missing_counts(dictionary_text: str, dataset_name: str) -> dict[str, int]:
    marker = f"`data/processed/{dataset_name}.parquet`"
    heading = dictionary_text.find(marker)
    assert heading >= 0, f"Missing data-dictionary section for {dataset_name}"
    next_section = dictionary_text.find("\n## ", heading + len(marker))
    section = dictionary_text[heading: next_section if next_section >= 0 else None]
    counts: dict[str, int] = {}
    missing_index: int | None = None
    for line in section.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if cells and "column" in cells[0].lower() and any("missing" in cell.lower() for cell in cells):
            missing_index = next(i for i, cell in enumerate(cells) if "missing" in cell.lower())
            continue
        if missing_index is None or len(cells) <= missing_index:
            continue
        columns = re.findall(r"`([^`]+)`", cells[0])
        if not columns:
            continue
        documented = [int(value) for value in re.findall(r"(?<![\d.])(\d+)(?=\s*(?:,|\(|$))", cells[missing_index])]
        assert documented, f"Missing documented NA count for {columns}"
        if len(documented) == 1:
            documented *= len(columns)
        assert len(documented) == len(columns), f"Ambiguous NA counts for {columns}: {cells[missing_index]}"
        counts.update(dict(zip(columns, documented, strict=True)))
    assert counts, f"No missing-value documentation parsed for {dataset_name}"
    return counts


def test_data_dictionary_and_leakage_guarantees() -> None:
    dict_path = ROOT / "docs" / "DATA_DICTIONARY.md"
    assert dict_path.is_file()
    dict_text = dict_path.read_text(encoding="utf-8")

    panel = pd.read_parquet(PROCESSED / "monthly_master.parquet")
    crops = pd.read_parquet(PROCESSED / "annual_master.parquet")
    rainfall = pd.read_parquet(PROCESSED / "pakistan_rainfall_spi_monthly.parquet")

    # Every processed-table column has a documented missing count matching the artifact.
    for dataset_name, frame in (("monthly_master", panel), ("annual_master", crops), ("pakistan_rainfall_spi_monthly", rainfall)):
        documented = _documented_missing_counts(dict_text, dataset_name)
        assert set(frame.columns) == set(documented), f"Data-dictionary coverage mismatch for {dataset_name}"
        actual = frame.isna().sum().astype(int).to_dict()
        assert actual == documented, f"Documented NA counts differ from {dataset_name}: {actual} != {documented}"

    expected_months = pd.date_range(panel["date"].min(), panel["date"].max(), freq="MS")
    assert panel["date"].reset_index(drop=True).equals(pd.Series(expected_months, name="date"))
    assert not crops.duplicated(["area", "crop", "element", "year"]).any()

    # Verify all parquet columns are formally documented in DATA_DICTIONARY.md
    for col in panel.columns:
        assert f"`{col}`" in dict_text or col in dict_text, f"Column {col} missing from data dictionary"
    for col in crops.columns:
        assert f"`{col}`" in dict_text or col in dict_text, f"Column {col} missing from data dictionary"

    # Leakage Prevention Check: verify no forward-looking / lead columns or post-period statistics exist
    forbidden_tokens = ("lead", "future", "ahead", "forward_mean", "full_sample")
    for col in panel.columns:
        assert not any(tok in col.lower() for tok in forbidden_tokens), f"Potential leakage column: {col}"
    for col in crops.columns:
        assert not any(tok in col.lower() for tok in forbidden_tokens), f"Potential leakage column: {col}"

    # Verify causal trailing construction: crops baseline at t must equal mean of years [t-5 .. t-1]
    pak_wheat = crops[(crops["area"] == "Pakistan") & (crops["crop"] == "wheat") & (crops["element"] == "Yield")].sort_values("year")
    for _, row in pak_wheat[pak_wheat["year"] >= 1970].iterrows():
        yr = row["year"]
        prev_5 = pak_wheat[(pak_wheat["year"] >= yr - 5) & (pak_wheat["year"] < yr)]["value"]
        assert abs(row["yield_baseline_5y"] - prev_5.mean()) < 1e-6
