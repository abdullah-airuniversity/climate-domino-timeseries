"""Leakage-safe expanding-window forecast evaluation helpers."""
from __future__ import annotations
import numpy as np
import pandas as pd

def rolling_origins(n: int, initial: int, max_horizon: int) -> list[int]:
    if initial < 1 or max_horizon < 1 or n < initial + max_horizon:
        raise ValueError("Insufficient observations for configured rolling origins")
    return list(range(initial - 1, n - max_horizon))

def metric_row(actual: np.ndarray, pred: np.ndarray, lower: np.ndarray, upper: np.ndarray) -> dict[str, float | int]:
    err=np.asarray(actual,dtype=float)-np.asarray(pred,dtype=float)
    denom=np.abs(actual)
    return {"n":int(len(err)),"mae":float(np.mean(np.abs(err))),"rmse":float(np.sqrt(np.mean(err**2))),
      "mape_pct":float(np.mean(np.abs(err[denom>1e-12]/actual[denom>1e-12]))*100) if np.any(denom>1e-12) else float("nan"),
      "coverage_95":float(np.mean((actual>=lower)&(actual<=upper))),"mean_interval_width":float(np.mean(upper-lower))}
