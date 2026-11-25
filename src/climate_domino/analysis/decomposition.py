"""Descriptive seasonal-trend decomposition helpers."""
from __future__ import annotations

import pandas as pd
from statsmodels.tsa.seasonal import STL


def stl_components(
    dates: pd.Series,
    values: pd.Series,
    period: int = 12,
    minimum_observations: int = 36,
) -> pd.DataFrame:
    """Return STL trend/seasonal/remainder for a complete monthly series, preserving units.

    No missing observations are imputed. Leading/trailing missing values are trimmed;
    an internal gap or non-monthly date sequence raises a validation error.
    """
    index = pd.DatetimeIndex(pd.to_datetime(dates, errors="raise"))
    series = pd.to_numeric(values, errors="coerce").set_axis(index).sort_index()
    series = series.loc[series.first_valid_index():series.last_valid_index()]
    if series.empty or series.isna().any():
        raise ValueError("STL input has no observations or contains internal missing values")
    expected = pd.date_range(series.index.min(), series.index.max(), freq="MS")
    if not series.index.equals(expected):
        raise ValueError("STL dates are not a complete month-start sequence")
    if len(series) < minimum_observations:
        raise ValueError(f"STL needs at least {minimum_observations} observations; found {len(series)}")
    if period < 2:
        raise ValueError("STL period must be at least 2")
    result = STL(series, period=period, robust=True).fit()
    return pd.DataFrame({
        "date": series.index,
        "observed": series.to_numpy(),
        "trend": result.trend.to_numpy(),
        "seasonal": result.seasonal.to_numpy(),
        "remainder": result.resid.to_numpy(),
    })
