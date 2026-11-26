from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from statsmodels.tsa.api import VAR

from climate_domino.config import load_settings
from climate_domino.models.var import (
    build_stationary_var_matrix,
    generalized_irfs,
    headline_cpi_yoy,
    residual_bootstrap_irfs,
)
from pipelines.s06_var_irf import FIGURES, OUTPUTS, TABLES, check

ROOT = Path(__file__).resolve().parents[1]


def test_headline_cpi_splice_uses_overlap_then_pbs_extension() -> None:
    monthly = pd.read_parquet(ROOT / "data/processed/monthly_master.parquet")
    cpi, meta = headline_cpi_yoy(monthly)
    assert meta["overlap_n"] == 14
    assert meta["overlap_max_abs_difference_pp"] < 0.25
    assert meta["splice_date"] == "2025-04-01"
    assert cpi.loc["2026-10-01"] == monthly.loc[monthly.date.eq("2026-10-01"), "pbs_headline_yoy_pct"].iloc[0]


def test_var_matrix_is_stationary_transformed_complete_monthly_sample() -> None:
    settings = load_settings(ROOT)
    monthly = pd.read_parquet(ROOT / "data/processed/monthly_master.parquet")
    matrix, diagnostics, metadata = build_stationary_var_matrix(monthly, settings.analysis["phase6"]["variables"])
    assert matrix.index.is_monotonic_increasing and not matrix.isna().any().any()
    assert matrix.index.to_period("M").is_unique
    assert matrix.index.freqstr == "MS"
    assert len(matrix) >= 120
    assert set(diagnostics.transform_used).issubset({"level", "first_difference"})
    assert metadata["overlap_n"] == 14


def test_generalized_irf_horizon_zero_matches_covariance_formula() -> None:
    rng = np.random.default_rng(473)
    data = pd.DataFrame(rng.normal(size=(160, 3)), columns=["a", "b", "c"])
    result = VAR(data).fit(1)
    response = generalized_irfs(result, horizon=4)
    sigma = np.asarray(result.sigma_u)
    assert response.shape == (5, 3, 3)
    expected = np.column_stack([sigma[:, j] / np.sqrt(sigma[j, j]) for j in range(3)])
    assert np.allclose(response[0], expected)


def test_residual_bootstrap_irfs_are_reproducible() -> None:
    rng = np.random.default_rng(473)
    data = pd.DataFrame(rng.normal(size=(100, 2)), columns=["a", "b"])
    first = residual_bootstrap_irfs(data, lag=1, horizon=3, replications=8, seed=473, order=["a", "b"], block_length=12)
    second = residual_bootstrap_irfs(data, lag=1, horizon=3, replications=8, seed=473, order=["a", "b"], block_length=12)
    assert first[0].shape == (8, 4, 2, 2)
    assert first[2] == 0
    assert np.allclose(first[0], second[0])
    assert np.allclose(first[1], second[1])


def test_phase6_outputs_registered_and_irf_contracts_hold() -> None:
    settings = load_settings(ROOT)
    assert check(settings)
    for relative in OUTPUTS:
        assert (ROOT / relative).is_file()
    registry = json.loads((ROOT / "results/registry.json").read_text(encoding="utf-8"))["results"]
    assert set(TABLES).issubset(registry)
    assert all(registry[key]["stage"] == "s06_var_irf" for key in [*TABLES, *FIGURES, "S-VAR-01"])
    irfs = pd.read_csv(ROOT / "results/tables" / TABLES["T-IRF-01"])
    fevd = pd.read_csv(ROOT / "results/tables" / TABLES["T-FEVD-01"])
    assert irfs.horizon_months.max() == settings.analysis["phase6"]["irf_horizon_months"]
    assert irfs.lower_95.le(irfs.upper_95).all()
    min_boot = int(np.ceil(settings.analysis["phase6"]["residual_bootstrap_replications"] * settings.analysis["phase6"]["residual_bootstrap_min_success_fraction"]))
    assert irfs.bootstrap_replications.min() >= min_boot
    assert irfs.bootstrap_method.str.contains("block=12 months").all()
    sums = fevd.groupby(["horizon_months", "response"]).variance_share.sum()
    assert np.allclose(sums, 1.0, atol=1e-6)
    assert fevd.horizon_months.max() == settings.analysis["phase6"]["irf_horizon_months"]
    residuals = pd.read_csv(ROOT / "results/tables" / TABLES["T-VAR-06"])
    assert residuals.ljung_box_pvalue_bh.between(0, 1).all()
    for result_id in FIGURES:
        record = registry[result_id]
        assert record["params"]["dpi"] == 300
        assert record["params"]["source_note"] and record["params"]["takeaway"]
        with Image.open(ROOT / record["payload"]) as image:
            assert image.format == "PNG" and image.info["dpi"][0] >= 299
