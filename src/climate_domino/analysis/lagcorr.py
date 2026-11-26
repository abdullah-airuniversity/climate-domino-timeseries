"""Prewhitened monthly cross-correlation and circular-shift placebo utilities."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import t as student_t
from statsmodels.tsa.ar_model import AutoReg


def _prewhiten_pair(x: pd.Series, y: pd.Series, max_ar: int = 12) -> tuple[np.ndarray, np.ndarray, int]:
    """Fit an AIC-selected AR to predictor x and apply its filter to response y."""
    pair = pd.concat([x.rename("x"), y.rename("y")], axis=1).dropna()
    if len(pair) < max(36, 3 * max_ar) or not pair.index.is_monotonic_increasing:
        raise ValueError("need at least 36 paired regular observations for prewhitening")
    if isinstance(pair.index, pd.DatetimeIndex):
        if not pair.index.to_period("M").is_unique:
            raise ValueError("duplicate monthly observations")
        expected = pd.date_range(pair.index.min(), pair.index.max(), freq="MS")
        if not pair.index.equals(expected):
            raise ValueError("prewhitening requires complete monthly observations; internal gaps are not treated as adjacent months")
        pair.index = pd.DatetimeIndex(pair.index, freq="MS")
    best = (np.inf, 0)
    for lag in range(0, min(max_ar, max(1, len(pair) // 5)) + 1):
        if lag == 0:
            residual = pair.x - pair.x.mean()
            score = len(pair) * np.log(np.mean(residual**2))
        else:
            try:
                fit = AutoReg(pair.x, lags=lag, trend="c", hold_back=max_ar if max_ar < len(pair) // 3 else lag).fit()
                score = float(fit.aic)
            except (ValueError, np.linalg.LinAlgError):
                continue
        if score < best[0]:
            best = (score, lag)
    lag = best[1]
    if lag == 0:
        return (pair.x.to_numpy() - pair.x.mean(), pair.y.to_numpy() - pair.y.mean(), 0)
    fit = AutoReg(pair.x, lags=lag, trend="c").fit()
    params = np.asarray(fit.params, dtype=float)
    # Apply identical AR polynomial to both series after dropping initial lag rows.
    x_values = pair.x.to_numpy(dtype=float)
    y_values = pair.y.to_numpy(dtype=float)
    intercept = params[0]
    x_resid, y_filtered = [], []
    for t in range(lag, len(pair)):
        x_pred = intercept + sum(params[j + 1] * x_values[t - j - 1] for j in range(lag))
        y_pred = intercept + sum(params[j + 1] * y_values[t - j - 1] for j in range(lag))
        x_resid.append(x_values[t] - x_pred)
        y_filtered.append(y_values[t] - y_pred)
    return np.asarray(x_resid), np.asarray(y_filtered), lag


def cross_correlation_table(x: pd.Series, y: pd.Series, max_lag: int = 24, max_ar: int = 12) -> pd.DataFrame:
    """Correlate prewhitened x_t with y_(t+lag), with approximate white-noise bands."""
    if max_lag < 0:
        raise ValueError("max_lag must be nonnegative")
    xw, yw, ar_lag = _prewhiten_pair(x, y, max_ar=max_ar)
    rows = []
    for lag in range(max_lag + 1):
        xa, ya = (xw[:-lag], yw[lag:]) if lag else (xw, yw)
        n = len(xa)
        corr = float(np.corrcoef(xa, ya)[0, 1]) if n >= 3 and np.std(xa) > 0 and np.std(ya) > 0 else np.nan
        band = 1.96 / np.sqrt(n) if n else np.nan
        if n > 2 and np.isfinite(corr) and abs(corr) < 1:
            statistic = corr * np.sqrt((n - 2) / max(1e-15, 1 - corr**2))
            pvalue = float(2 * student_t.sf(abs(statistic), n - 2))
        else:
            pvalue = np.nan
        rows.append({"lag_months": lag, "n": n, "correlation": corr, "pvalue_approx": pvalue, "ci_low_approx": -band, "ci_high_approx": band, "prewhiten_ar_lag": ar_lag})
    return pd.DataFrame(rows)


def circular_shift_placebo(x: pd.Series, y: pd.Series, shifts: list[int], max_lag: int = 24) -> pd.DataFrame:
    """Report the strongest absolute prewhitened CCF after predeclared circular shifts."""
    pair = pd.concat([x.rename("x"), y.rename("y")], axis=1).dropna()
    rows = []
    for shift in shifts:
        if not 0 < shift < len(pair):
            raise ValueError(f"placebo shift {shift} must be within the paired sample")
        shifted = pair.x.copy()
        shifted.iloc[:] = np.roll(shifted.to_numpy(), shift)
        ccf = cross_correlation_table(shifted, pair.y, max_lag=max_lag)
        best = ccf.loc[ccf.correlation.abs().idxmax()]
        rows.append({"shift_months": shift, "peak_lag_months": int(best.lag_months), "peak_abs_correlation": float(abs(best.correlation)), "n": int(best.n)})
    return pd.DataFrame(rows)
