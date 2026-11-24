"""Forecasting interface."""
from dataclasses import dataclass
from typing import Protocol
import pandas as pd
@dataclass(frozen=True)
class ForecastResult:
    mean: pd.Series
    lower: pd.Series | None = None
    upper: pd.Series | None = None
class Forecaster(Protocol):
    name: str
    def fit(self, y_train: pd.Series, X_train: pd.DataFrame | None) -> "Forecaster": ...
    def predict(self, horizon: int, X_future: pd.DataFrame | None) -> ForecastResult: ...
