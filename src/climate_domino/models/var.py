"""Pakistan VAR preparation, diagnostics, generalized responses, and bootstrap helpers."""
from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.tsa.api import VAR

from climate_domino.analysis.stationarity import diagnose_stationarity


def headline_cpi_yoy(monthly: pd.DataFrame, max_overlap_difference: float = 0.25) -> tuple[pd.Series, dict[str, object]]:
    """Derive Pakistan headline CPI YoY from World Bank index, then extend with PBS YoY."""
    required = {"date", "wb_headline_cpi_index", "pbs_headline_yoy_pct"}
    if not required.issubset(monthly.columns):
        raise ValueError(f"headline CPI construction missing columns: {sorted(required - set(monthly.columns))}")
    frame = monthly.set_index(pd.to_datetime(monthly["date"])).sort_index()
    wb_index = pd.to_numeric(frame["wb_headline_cpi_index"], errors="coerce")
    wb_yoy = wb_index.pct_change(12, fill_method=None) * 100.0
    pbs_yoy = pd.to_numeric(frame["pbs_headline_yoy_pct"], errors="coerce")
    wb_last = wb_index.last_valid_index()
    if wb_last is None:
        raise ValueError("World Bank headline CPI index has no observations")
    overlap = pd.concat([wb_yoy.rename("wb"), pbs_yoy.rename("pbs")], axis=1)
    overlap = overlap.loc[:wb_last].dropna()
    if len(overlap) < 12:
        raise ValueError(f"headline CPI splice requires at least 12 overlap months, got {len(overlap)}")
    differences = (overlap.wb - overlap.pbs).abs()
    if float(differences.max()) > max_overlap_difference:
        raise ValueError(f"headline CPI overlap max difference {differences.max():.3f} pp exceeds configured limit")
    combined = wb_yoy.copy()
    combined.loc[combined.index > wb_last] = pbs_yoy.loc[pbs_yoy.index > wb_last]
    combined.name = "headline_cpi_yoy_pct"
    provenance = {
        "wb_first_yoy_date": str(wb_yoy.first_valid_index().date()),
        "wb_last_date": str(wb_last.date()),
        "pbs_first_date": str(pbs_yoy.first_valid_index().date()),
        "pbs_last_date": str(pbs_yoy.last_valid_index().date()),
        "overlap_n": int(len(overlap)),
        "overlap_start": str(overlap.index.min().date()),
        "overlap_end": str(overlap.index.max().date()),
        "overlap_mean_abs_difference_pp": float(differences.mean()),
        "overlap_max_abs_difference_pp": float(differences.max()),
        "splice_date": str((wb_last + pd.offsets.MonthBegin(1)).date()),
    }
    return combined, provenance


def build_stationary_var_matrix(
    monthly: pd.DataFrame,
    variables: list[str],
    alpha: float = 0.05,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    """Build an unfilled complete-case monthly VAR matrix and select stationary transforms."""
    frame = monthly.copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="raise")
    headline, provenance = headline_cpi_yoy(frame)
    frame = frame.set_index("date")
    frame["headline_cpi_yoy_pct"] = headline.reindex(frame.index)
    absent = sorted(set(variables) - set(frame.columns))
    if absent:
        raise ValueError(f"VAR variables missing: {absent}")
    raw = frame[variables].apply(pd.to_numeric, errors="coerce")
    sample = raw.dropna()
    expected = pd.date_range(sample.index.min(), sample.index.max(), freq="MS")
    if sample.empty or not sample.index.equals(expected):
        raise ValueError("common VAR sample is empty or has internal missing months; no imputation is allowed")
    if len(sample) < 60:
        raise ValueError(f"common VAR sample has {len(sample)} months; minimum is 60")
    rows = []
    transformed = {}
    for name in variables:
        diag = diagnose_stationarity(sample[name], name, alpha)
        mode = "level" if diag["interpretation"] == "evidence_consistent_with_stationarity" else "first_difference"
        values = sample[name] if mode == "level" else sample[name].diff()
        values.name = name
        transformed[name] = values
        rows.append({**diag, "transform_used": mode, "transform_reason": diag["interpretation"]})
    matrix = pd.DataFrame(transformed, index=sample.index).dropna()
    matrix.index = pd.date_range(matrix.index.min(), periods=len(matrix), freq="MS", name="date")
    return matrix, pd.DataFrame(rows), provenance


def fit_var_with_selected_lag(data: pd.DataFrame, maxlags: int, criterion: str = "aic",
                              exog: pd.DataFrame | None = None):
    """Select VAR lag by configured information criterion and fit the stationary system."""
    if criterion not in {"aic", "bic"}:
        raise ValueError("criterion must be aic or bic")
    if len(data) <= maxlags * data.shape[1] + data.shape[1] + 10:
        raise ValueError("sample is too short for configured lag search and system size")
    model = VAR(data, exog=exog)
    selection = model.select_order(maxlags=maxlags, trend="c")
    selected = selection.selected_orders.get(criterion)
    lag = max(1, int(selected or 1))
    result = model.fit(lag, trend="c")
    return result, selection, lag


def model_diagnostics(result, whiteness_lags: int) -> dict[str, object]:
    """Return stability, residual whiteness, and residual-normality diagnostics."""
    nlags = max(int(whiteness_lags), int(result.k_ar) + 1)
    whiteness = result.test_whiteness(nlags=nlags, adjusted=True)
    normality = result.test_normality(signif=0.05)
    return {
        "stable": bool(result.is_stable()),
        "max_root_modulus_inverse": float(np.max(np.abs(result.roots))) if len(result.roots) else np.nan,
        "residual_whiteness_lags": nlags,
        "residual_whiteness_statistic": float(whiteness.test_statistic),
        "residual_whiteness_pvalue": float(whiteness.pvalue),
        "residual_whiteness_reject_5pct": bool(whiteness.pvalue < 0.05),
        "normality_statistic": float(normality.test_statistic),
        "normality_pvalue": float(normality.pvalue),
        "normality_reject_5pct": bool(normality.pvalue < 0.05),
        "n_obs": int(result.nobs),
        "n_equations": int(result.neqs),
        "lag_order": int(result.k_ar),
    }


def generalized_irfs(result, horizon: int) -> np.ndarray:
    """Pesaran-Shin generalized responses; output dimensions are h × response × impulse."""
    ma = result.ma_rep(maxn=horizon)
    covariance = np.asarray(result.sigma_u, dtype=float)
    out = np.empty((horizon + 1, result.neqs, result.neqs), dtype=float)
    for impulse in range(result.neqs):
        shock = covariance[:, impulse] / np.sqrt(covariance[impulse, impulse])
        out[:, :, impulse] = np.einsum("hij,j->hi", ma, shock)
    return out


def residual_bootstrap_irfs(
    data: pd.DataFrame,
    lag: int,
    horizon: int,
    replications: int,
    seed: int,
    order: list[str],
    block_length: int = 12,
) -> tuple[np.ndarray, np.ndarray, int]:
    """Refit circular moving-block residual-bootstrap VARs and return two IRF arrays."""
    if block_length < 1 or replications < 1:
        raise ValueError("block_length and replications must be positive")
    base = data[order]
    fitted = VAR(base).fit(lag, trend="c")
    residuals = np.asarray(fitted.resid, dtype=float)
    residuals = residuals - residuals.mean(axis=0, keepdims=True)
    params = np.asarray(fitted.params, dtype=float)
    values = base.to_numpy(dtype=float)
    rng = np.random.default_rng(seed)
    orth_samples, gen_samples = [], []
    total = len(values)
    for _ in range(replications):
        simulated = np.empty_like(values)
        simulated[:lag] = values[:lag]
        required = total - lag
        n_blocks = int(np.ceil(required / block_length))
        starts = rng.integers(0, len(residuals), size=n_blocks)
        sampled_errors = np.concatenate([
            residuals[(start + np.arange(block_length)) % len(residuals)] for start in starts
        ], axis=0)[:required]
        for t in range(lag, total):
            regressors = [1.0]
            for order_lag in range(1, lag + 1):
                regressors.extend(simulated[t - order_lag].tolist())
            simulated[t] = np.asarray(regressors) @ params + sampled_errors[t - lag]
        boot = VAR(pd.DataFrame(simulated, columns=order)).fit(lag, trend="c")
        if not boot.is_stable():
            continue
        orth_samples.append(boot.irf(horizon).orth_irfs)
        gen_samples.append(generalized_irfs(boot, horizon))
    return np.asarray(orth_samples), np.asarray(gen_samples), replications - len(orth_samples)
