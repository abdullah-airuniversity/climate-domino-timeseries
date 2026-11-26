import numpy as np
import pytest
from climate_domino.evaluation.forecasting import rolling_origins, metric_row

def test_expanding_origins_preserve_horizon_and_initial_window():
    got=rolling_origins(150,120,12)
    assert got[0]==119 and got[-1]==137 and len(got)==19

def test_rolling_origins_reject_insufficient_sample():
    with pytest.raises(ValueError,match="Insufficient"): rolling_origins(131,120,12)

def test_metrics_include_interval_coverage_and_percentage_error():
    m=metric_row(np.array([10.,20.]),np.array([9.,22.]),np.array([8.,21.]),np.array([11.,23.]))
    assert m["n"]==2 and m["mae"]==1.5 and m["coverage_95"]==0.5
    assert np.isclose(m["mape_pct"],10.0)
