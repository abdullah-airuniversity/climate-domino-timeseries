"""Lag-selected bivariate predictive precedence tests (not causal identification)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.tsa.api import VAR
from statsmodels.tsa.stattools import grangercausalitytests


def granger_lag_test(predictor: pd.Series, outcome: pd.Series, max_lag: int = 12) -> dict[str, object]:
    """Select bivariate VAR lag by AIC/BIC, then test predictor precedes outcome."""
    pair = pd.concat([outcome.rename("outcome"), predictor.rename("predictor")], axis=1).dropna()
    if len(pair) < max(36, 4 * max_lag):
        raise ValueError(f"insufficient paired sample ({len(pair)}) for max lag {max_lag}")
    if not np.isfinite(pair.to_numpy(dtype=float)).all() or pair.nunique().min() < 2:
        raise ValueError("Granger input must be finite and nonconstant")
    selection = VAR(pair).select_order(maxlags=max_lag, trend="c")
    aic_lag = int(selection.selected_orders["aic"] or 1)
    bic_lag = int(selection.selected_orders["bic"] or 1)
    tests = grangercausalitytests(pair, maxlag=max(aic_lag, bic_lag))
    aic_p = float(tests[aic_lag][0]["ssr_ftest"][1])
    bic_p = float(tests[bic_lag][0]["ssr_ftest"][1])
    return {
        "n": int(len(pair)), "first_date": str(pair.index.min().date()), "last_date": str(pair.index.max().date()),
        "aic_lag": aic_lag, "aic_pvalue": aic_p, "bic_lag": bic_lag, "bic_pvalue": bic_p,
    }
