from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from climate_domino.analysis.granger import granger_lag_test
from climate_domino.analysis.lagcorr import cross_correlation_table
from climate_domino.analysis.stationarity import bh_fdr, diagnose_stationarity
from climate_domino.config import load_settings
from pipelines.s05_stationarity_lag_granger import OUTPUTS, TABLES, check

ROOT = Path(__file__).resolve().parents[1]


def test_bh_fdr_known_values_and_empty_family() -> None:
    assert np.allclose(bh_fdr([0.01, 0.04, 0.03, 0.002]), [0.02, 0.04, 0.04, 0.008])
    assert bh_fdr([]) == []


def test_stationarity_rejects_gaps_and_reports_contradictory_evidence() -> None:
    dates = pd.date_range("2000-01-01", periods=180, freq="MS")
    rng = np.random.default_rng(473)
    trend = pd.Series(np.cumsum(rng.normal(size=len(dates))), index=dates)
    result = diagnose_stationarity(trend, "random_walk")
    assert result["interpretation"] in {"evidence_consistent_with_nonstationarity", "tests_disagree_or_are_inconclusive"}
    trend.iloc[50] = np.nan
    with pytest.raises(ValueError, match="missing"):
        diagnose_stationarity(trend, "gapped")


def test_prewhitened_ccf_has_configured_lag_rows_and_bands() -> None:
    rng = np.random.default_rng(473)
    n = 240
    dates = pd.date_range("2000-01-01", periods=n, freq="MS")
    x = pd.Series(rng.normal(size=n), index=dates)
    y = pd.Series(rng.normal(size=n), index=dates)
    y.iloc[2:] += 0.7 * x.iloc[:-2].to_numpy()
    table = cross_correlation_table(x, y, max_lag=8, max_ar=4)
    assert table.lag_months.tolist() == list(range(9))
    assert table.n.is_monotonic_decreasing
    assert table.loc[table.lag_months.eq(2), "correlation"].iloc[0] > 0.4
    assert table.pvalue_approx.between(0, 1).all()


def test_granger_selects_aic_bic_lags_and_labels_sample() -> None:
    rng = np.random.default_rng(473)
    n = 220
    dates = pd.date_range("2000-01-01", periods=n, freq="MS")
    x = rng.normal(size=n)
    y = rng.normal(size=n)
    for t in range(1, n):
        y[t] += 0.55 * x[t - 1]
    result = granger_lag_test(pd.Series(x, index=dates), pd.Series(y, index=dates), max_lag=6)
    assert 1 <= result["aic_lag"] <= 6
    assert 1 <= result["bic_lag"] <= 6
    assert result["n"] == n
    assert result["first_date"] == "2000-01-01"


def test_phase5_outputs_are_registered_and_fdr_counts_all_tests() -> None:
    settings = load_settings(ROOT)
    assert check(settings)
    for relative in OUTPUTS:
        assert (ROOT / relative).is_file()
    tables = {key: pd.read_csv(ROOT / "results/tables" / filename) for key, filename in TABLES.items()}
    assert len(tables["T-ST-01"]) == len(settings.analysis["phase5"]["variables"])
    expected_ccf_tests = len(settings.analysis["phase5"]["links"]) * (settings.analysis["phase5"]["max_lag_months"] + 1)
    assert len(tables["T-LAG-01"]) == expected_ccf_tests
    assert len(tables["T-LAG-03"]) == len(settings.analysis["phase5"]["links"])
    assert tables["T-LAG-03"].p_adjusted_bh_within_link.between(0, 1).all()
    assert tables["T-LAG-01"].reject_fdr.notna().all()
    assert "lunar" not in " ".join(tables["T-GR-01"].predictor.tolist()).lower()
    registry = json.loads((ROOT / "results/registry.json").read_text(encoding="utf-8"))["results"]
    for result_id in TABLES:
        assert registry[result_id]["stage"] == "s05_stationarity_lag_granger"
