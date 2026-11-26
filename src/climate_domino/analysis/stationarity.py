"""Stationarity diagnostics for regular monthly series."""
from __future__ import annotations

import numpy as np
import pandas as pd
import warnings
from statsmodels.tsa.stattools import adfuller, kpss
from statsmodels.tools.sm_exceptions import InterpolationWarning


def diagnose_stationarity(series: pd.Series, name: str, alpha: float = 0.05) -> dict[str, object]:
    """Run ADF and KPSS on a complete, contiguous monthly series; values retain input units."""
    values = pd.to_numeric(series, errors="coerce")
    if values.isna().any() or not np.isfinite(values.to_numpy(dtype=float)).all():
        raise ValueError(f"{name}: stationarity input contains missing or non-finite values")
    if len(values) < 24 or values.nunique() < 2:
        raise ValueError(f"{name}: need at least 24 observations and non-constant data")
    adf = adfuller(values.to_numpy(dtype=float), regression="c", autolag="AIC", result_object=True)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", InterpolationWarning)
        kp = kpss(values.to_numpy(dtype=float), regression="c", nlags="auto", result_object=True)
    bound_messages = [str(item.message).lower() for item in caught if issubclass(item.category, InterpolationWarning)]
    if any("greater" in message for message in bound_messages):
        kpss_bound = "p_greater_than_table_max"
    elif any("smaller" in message for message in bound_messages):
        kpss_bound = "p_less_than_table_min"
    else:
        kpss_bound = "within_lookup_table"
    adf_reject = bool(adf.pvalue < alpha)
    kpss_reject = bool(kp.pvalue < alpha)
    if adf_reject and not kpss_reject:
        interpretation = "evidence_consistent_with_stationarity"
        recommended = "level"
    elif not adf_reject and kpss_reject:
        interpretation = "evidence_consistent_with_nonstationarity"
        recommended = "first_difference"
    else:
        interpretation = "tests_disagree_or_are_inconclusive"
        recommended = "sensitivity_level_and_first_difference"
    return {
        "series": name,
        "n": int(len(values)),
        "first_date": str(values.index.min().date()) if isinstance(values.index, pd.DatetimeIndex) else "",
        "last_date": str(values.index.max().date()) if isinstance(values.index, pd.DatetimeIndex) else "",
        "adf_statistic": float(adf.statistic),
        "adf_pvalue": float(adf.pvalue),
        "adf_lags": int(adf.lags),
        "kpss_statistic": float(kp.statistic),
        "kpss_pvalue": float(kp.pvalue),
        "kpss_lags": int(kp.lags),
        "kpss_pvalue_bound": kpss_bound,
        "alpha": float(alpha),
        "adf_reject_unit_root": adf_reject,
        "kpss_reject_stationarity": kpss_reject,
        "interpretation": interpretation,
        "recommended_transform": recommended,
    }


def bh_fdr(p_values: list[float], q: float = 0.05) -> list[float]:
    """Benjamini-Hochberg adjusted p-values, returned in original order."""
    if not 0 < q < 1 or any(not np.isfinite(p) or p < 0 or p > 1 for p in p_values):
        raise ValueError("p-values must be finite in [0, 1] and q in (0, 1)")
    n = len(p_values)
    if n == 0:
        return []
    order = np.argsort(p_values)
    sorted_p = np.asarray(p_values, dtype=float)[order]
    adjusted = np.minimum.accumulate((sorted_p * n / np.arange(1, n + 1))[::-1])[::-1]
    output = np.empty(n, dtype=float)
    output[order] = np.minimum(adjusted, 1.0)
    return output.tolist()
