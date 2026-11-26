import gzip
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from climate_domino.analysis.global_module import build_global_season_panel, global_commodity_lags, summarize_global_rainfall
from climate_domino.data.sources.gpcc import aggregate_gpcc_global_boxes


def test_gpcc_global_box_aggregation_uses_observed_cells_and_cos_lat_weights(tmp_path: Path):
    raw_nc = tmp_path / "fixture.nc"
    dates = pd.date_range("2000-01-01", periods=2, freq="MS")
    values = np.array([[[10.0, 20.0], [30.0, np.nan]], [[12.0, 22.0], [32.0, np.nan]]])
    ds = xr.Dataset({"precip": (("time", "lat", "lon"), values)},
                    coords={"time": dates, "lat": [10.0, 0.0], "lon": [20.0, 21.0]})
    ds["precip"].attrs["units"] = "mm/month"
    ds.to_netcdf(raw_nc)
    archive = tmp_path / "fixture.nc.gz"
    with raw_nc.open("rb") as source, gzip.open(archive, "wb") as target:
        target.write(source.read())
    result = aggregate_gpcc_global_boxes([archive], {"box": {"bounds": [19.0, -1.0, 22.0, 11.0]}})
    assert result.date.tolist() == list(dates)
    assert result.n_land_cells.tolist() == [3, 3]
    assert result.coverage_pct.tolist() == [100.0, 100.0]
    expected = np.average([10.0, 20.0, 30.0], weights=np.cos(np.deg2rad([10.0, 10.0, 0.0])))
    assert np.isclose(result.rainfall_mm.iloc[0], expected)


def test_global_season_panel_uses_wrapped_season_year_and_preceding_six_months():
    dates = pd.date_range("1980-01-01", "2012-12-01", freq="MS")
    monthly = pd.DataFrame({"date": dates, "roni": 0.0})
    rain = pd.DataFrame({"date": dates, "region": "test", "rainfall_mm": dates.month.astype(float)})
    regions = {"test": {"seasons": [{"name": "summer", "months": [12, 1, 2, 3], "wraps_year": True}]}}
    panel = build_global_season_panel(rain, monthly, regions, (1981, 2010), 0.5, 6)
    row = panel.loc[panel.season_year.eq(2001)].iloc[0]
    assert row.season_start == "2000-12-01"
    assert row.season_end == "2001-03-01"
    assert row.n_enso_months == 6
    assert row.enso_phase == "Neutral"
    assert np.isclose(row.season_rain_anom_mm, 0.0)
    assert row.enso_episode_id.startswith("test:summer:")


def test_rainfall_phase_comparisons_use_episodes_not_repeated_seasons():
    rows = []
    phases = [("El_Nino", 3), ("Neutral", 3), ("La_Nina", 3)]
    year = 2000
    for phase, count in phases:
        for episode_idx in range(count):
            # Two consecutive seasons in each phase episode must contribute one outcome.
            for repeat in range(2):
                rows.append({"region": "r", "season": "s", "season_year": year,
                             "enso_phase": phase, "enso_episode_id": f"{phase}-{episode_idx}",
                             "season_rain_anom_mm": float(episode_idx + repeat)})
                year += 1
    omnibus, comparisons = summarize_global_rainfall(pd.DataFrame(rows), ["El_Nino", "La_Nina", "Neutral"], 3, .05)
    assert omnibus.n_seasons.iloc[0] == 18
    assert omnibus.n_elnino_units.iloc[0] == 3
    assert comparisons.n_phase_units.tolist() == [3, 3]
    assert comparisons.n_neutral_units.tolist() == [3, 3]
    row_omnibus, row_pairs = summarize_global_rainfall(pd.DataFrame(rows), ["El_Nino", "La_Nina", "Neutral"], 3, .05, unit="season_row_sensitivity")
    assert row_omnibus.n_elnino_units.iloc[0] == 6
    assert row_omnibus.inference_unit.iloc[0] == "season_row_sensitivity"
    assert row_pairs.n_phase_units.tolist() == [6, 6]


def test_commodity_lag_table_includes_oil_controlled_hac_and_fdr():
    dates = pd.date_range("2000-01-01", periods=72, freq="MS")
    rng = np.random.default_rng(473)
    roni = rng.normal(size=len(dates))
    oil = rng.normal(size=len(dates))
    price = 100 + np.arange(len(dates)) * .2 + rng.normal(size=len(dates))
    monthly = pd.DataFrame({"date": dates, "roni": roni, "brent_oil_yoy_pct": oil, "wheat_usd_mt": price})
    result = global_commodity_lags(monthly, ["wheat_usd_mt"], 2, 2, .05, "brent_oil_yoy_pct", 2)
    assert result.lag_months.tolist() == [0, 1, 2]
    assert result.oil_controlled_roni_beta.notna().all()
    assert result.oil_controlled_pvalue_bh.between(0, 1).all()
    assert result.oil_controlled_fdr_family_tests.eq(3).all()
