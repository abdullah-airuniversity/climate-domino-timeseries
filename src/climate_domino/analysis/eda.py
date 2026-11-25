"""Pure exploratory summaries for monthly and annual climate-agriculture data."""
from __future__ import annotations

import numpy as np
import pandas as pd



def summary_statistics(
    monthly: pd.DataFrame,
    annual: pd.DataFrame,
    monthly_variables: list[str],
    annual_variables: list[str],
) -> pd.DataFrame:
    """Return frequency-separated descriptive statistics; never fills missing values."""
    records: list[dict[str, object]] = []
    missing = sorted(set(monthly_variables) - set(monthly.columns))
    if missing:
        raise ValueError(f"monthly_master lacks configured EDA variables: {missing}")
    for variable in monthly_variables:
        values = pd.to_numeric(monthly[variable], errors="coerce")
        observed = values.dropna()
        records.append(_stat_record("monthly_master", "monthly", variable, "all", values, observed))
    missing = sorted(set(annual_variables) - set(annual.columns))
    if missing:
        raise ValueError(f"annual_master lacks configured EDA variables: {missing}")
    for variable in annual_variables:
        if variable in {"value", "yield_anom_pct"} and {"area", "crop", "element"}.issubset(annual.columns):
            groups = annual.groupby(["area", "crop", "element"], dropna=False)
        else:
            groups = [(("all",), annual.drop_duplicates("year"))]
        for key, group in groups:
            values = pd.to_numeric(group[variable], errors="coerce")
            observed = values.dropna()
            group_label = "|".join(key) if isinstance(key, tuple) else str(key)
            records.append(_stat_record("annual_master", "annual", variable, group_label, values, observed))
    return pd.DataFrame.from_records(records)


def _stat_record(dataset, frequency, variable, group, values, observed):
    """Summarize one unit-homogeneous group."""
    return {
        "dataset": dataset,
        "frequency": frequency,
        "variable": variable,
        "group": group,
        "n": int(observed.size),
        "missing_n": int(values.isna().sum()),
        "missing_pct": float(values.isna().mean() * 100.0),
        "mean": float(observed.mean()) if not observed.empty else np.nan,
        "std": float(observed.std(ddof=1)) if observed.size > 1 else np.nan,
        "min": float(observed.min()) if not observed.empty else np.nan,
        "q25": float(observed.quantile(0.25)) if not observed.empty else np.nan,
        "median": float(observed.median()) if not observed.empty else np.nan,
        "q75": float(observed.quantile(0.75)) if not observed.empty else np.nan,
        "max": float(observed.max()) if not observed.empty else np.nan,
    }


def rainfall_monthly_profile(rainfall: pd.DataFrame) -> pd.DataFrame:
    """Summarize rainfall and anomalies by region and calendar month (mm/month)."""
    required = {"date", "region", "rainfall_mm", "rain_anom_mm", "spi_3"}
    if not required.issubset(rainfall.columns):
        raise ValueError(f"Rainfall table missing columns: {sorted(required - set(rainfall.columns))}")
    frame = rainfall.copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="raise")
    frame["calendar_month"] = frame["date"].dt.month
    return (
        frame.groupby(["region", "calendar_month"], as_index=False)
        .agg(
            n=("rainfall_mm", "count"),
            mean_rainfall_mm=("rainfall_mm", "mean"),
            sd_rainfall_mm=("rainfall_mm", "std"),
            mean_anomaly_mm=("rain_anom_mm", "mean"),
            mean_spi_3=("spi_3", "mean"),
        )
        .sort_values(["region", "calendar_month"])
        .reset_index(drop=True)
    )


def seasonal_rainfall_composites(
    rainfall: pd.DataFrame,
    enso: pd.DataFrame,
    seasons: dict[str, list[int]],
    preceding_enso_months: dict[str, list[int]],
    threshold: float,
) -> pd.DataFrame:
    """Descriptive region/season rainfall-anomaly composites by preceding-season RONI phase.

    Kharif is preceded by February-May ENSO; Rabi is preceded by June-September ENSO
    in the previous calendar year. Means are descriptive; this function runs no tests.
    """
    rain_required = {"date", "region", "rain_anom_mm"}
    enso_required = {"date", "roni"}
    if not rain_required.issubset(rainfall.columns) or not enso_required.issubset(enso.columns):
        raise ValueError("Seasonal composites require rainfall date/region/anomaly and ENSO date/RONI")
    rain = rainfall.copy()
    rain["date"] = pd.to_datetime(rain["date"], errors="raise")
    enso_frame = enso[["date", "roni"]].copy()
    enso_frame["date"] = pd.to_datetime(enso_frame["date"], errors="raise")
    enso_lookup = enso_frame.set_index("date")["roni"]
    rain_lookup = rain.set_index(["date", "region"])["rain_anom_mm"]
    years = sorted(rain["date"].dt.year.unique().tolist())
    records: list[dict[str, object]] = []
    for season, outcome_months in seasons.items():
        for year in years:
            if season.lower() == "kharif":
                outcome_dates = [pd.Timestamp(year, month, 1) for month in outcome_months]
                preceding_dates = [pd.Timestamp(year, month, 1) for month in preceding_enso_months[season]]
            elif season.lower() == "rabi":
                outcome_dates = [pd.Timestamp(year if month <= 3 else year - 1, month, 1) for month in outcome_months]
                preceding_dates = [pd.Timestamp(year - 1, month, 1) for month in preceding_enso_months[season]]
            else:
                raise ValueError(f"Unsupported configured season: {season}")
            preceding = enso_lookup.reindex(preceding_dates).dropna()
            if len(preceding) < 3:
                continue
            lagged_roni = float(preceding.mean())
            phase = "El_Nino" if lagged_roni >= threshold else "La_Nina" if lagged_roni <= -threshold else "Neutral"
            for region in rain["region"].drop_duplicates():
                values = rain_lookup.reindex([(date, region) for date in outcome_dates]).dropna()
                if len(values) != len(outcome_dates):
                    continue
                records.append({
                    "season": season,
                    "year": int(year),
                    "region": region,
                    "preceding_roni_mean": lagged_roni,
                    "preceding_enso_phase": phase,
                    "rain_anomaly_total_mm": float(values.sum()),
                })
    events = pd.DataFrame.from_records(records)
    if events.empty:
        raise ValueError("No complete season records available for composites")
    return (
        events.groupby(["season", "region", "preceding_enso_phase"], as_index=False)
        .agg(
            n_seasons=("year", "count"),
            first_year=("year", "min"),
            last_year=("year", "max"),
            mean_rain_anomaly_total_mm=("rain_anomaly_total_mm", "mean"),
            sd_rain_anomaly_total_mm=("rain_anomaly_total_mm", "std"),
            mean_preceding_roni=("preceding_roni_mean", "mean"),
        )
        .sort_values(["season", "region", "preceding_enso_phase"])
        .reset_index(drop=True)
    )


def correlation_matrix(frame: pd.DataFrame, variables: list[str], min_periods: int) -> pd.DataFrame:
    """Return pairwise-complete Pearson correlations for descriptive exploration only."""
    missing = sorted(set(variables) - set(frame.columns))
    if missing:
        raise ValueError(f"Correlation variables missing from monthly panel: {missing}")
    return frame[variables].apply(pd.to_numeric, errors="coerce").corr(min_periods=min_periods)


def extreme_observations(monthly, annual, monthly_variables, annual_variables, review_notes):
    """Return extrema for transparent source/context review; never changes source values."""
    rows = []
    for variable in monthly_variables:
        observed = monthly[["date", variable]].dropna(subset=[variable])
        if observed.empty:
            continue
        for label, idx in (("minimum", observed[variable].idxmin()), ("maximum", observed[variable].idxmax())):
            row = observed.loc[idx]
            rows.append({"dataset":"monthly_master","variable":variable,"group":"all","extreme":label,
                         "date_or_year":pd.Timestamp(row["date"]).strftime("%Y-%m"),
                         "value":float(row[variable]),"review_note":review_notes[variable]})
    for variable in annual_variables:
        groups = annual.groupby(["area","crop","element"],dropna=False) if variable == "yield_anom_pct" else [(("all",),annual.drop_duplicates("year"))]
        for key, group in groups:
            observed = group.dropna(subset=[variable])
            if observed.empty:
                continue
            group_label="|".join(key) if isinstance(key,tuple) else str(key)
            for label, idx in (("minimum", observed[variable].idxmin()), ("maximum", observed[variable].idxmax())):
                row=observed.loc[idx]
                rows.append({"dataset":"annual_master","variable":variable,"group":group_label,"extreme":label,
                             "date_or_year":str(int(row["year"])),"value":float(row[variable]),"review_note":review_notes[variable]})
    return pd.DataFrame.from_records(rows)
