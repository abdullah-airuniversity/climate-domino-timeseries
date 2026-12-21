import numpy as np
import pytest
import pandas as pd
from pathlib import Path
from climate_domino.evaluation.forecasting import rolling_origins, metric_row
from climate_domino.config import load_settings
from pipelines.s09_forecasting import check as forecast_stage_check

ROOT = Path(__file__).resolve().parents[1]

def test_expanding_origins_preserve_horizon_and_initial_window():
    got=rolling_origins(150,120,12)
    assert got[0]==119 and got[-1]==137 and len(got)==19

def test_rolling_origins_reject_insufficient_sample():
    with pytest.raises(ValueError,match="Insufficient"): rolling_origins(131,120,12)

def test_metrics_include_interval_coverage_and_percentage_error():
    m=metric_row(np.array([10.,20.]),np.array([9.,22.]),np.array([8.,21.]),np.array([11.,23.]))
    assert m["n"]==2 and m["mae"]==1.5 and m["coverage_95"]==0.5
    assert np.isclose(m["mape_pct"],10.0)

def test_exploratory_climate_ablation_uses_the_matched_registered_origins():
    assert forecast_stage_check(load_settings(ROOT))
    forecasts = pd.read_csv(ROOT / "results/tables/T-FCST-01.csv", parse_dates=["origin"])
    comparisons = pd.read_csv(ROOT / "results/tables/T-FCST-03.csv")
    ablation = comparisons.loc[comparisons.family.eq("exploratory_climate_increment_vs_controls_only")]
    assert set(forecasts.model) == {"naive", "seasonal_naive", "sarima", "sarimax_controls", "sarimax_climate_controls"}
    assert len(ablation) == 4 and set(ablation.horizon) == {1, 3, 6, 12}
    assert ablation.n.eq(76).all()
    assert ablation.p_fdr_bh.notna().all()
    for horizon in ablation.horizon:
        matched = forecasts.loc[forecasts.horizon.eq(horizon)].groupby("model").origin.nunique()
        assert matched.nunique() == 1 and matched.iloc[0] == 76
