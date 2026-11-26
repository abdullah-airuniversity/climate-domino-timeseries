"""Global regional climate, annual crop, and commodity-price association summaries."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import kruskal, mannwhitneyu, spearmanr
import statsmodels.api as sm

from climate_domino.analysis.lagcorr import cross_correlation_table
from climate_domino.analysis.stationarity import bh_fdr


def build_global_season_panel(rainfall: pd.DataFrame, monthly: pd.DataFrame,
                              region_config: dict[str, dict], baseline: tuple[int, int],
                              threshold: float, enso_lead_months: int) -> pd.DataFrame:
    """Calculate fixed-baseline seasonal rainfall anomalies and preceding RONI phases."""
    rain = rainfall.copy()
    climate = monthly.copy()
    rain["date"] = pd.to_datetime(rain.date)
    climate["date"] = pd.to_datetime(climate.date)
    if rain.duplicated(["region", "date"]).any() or climate.date.duplicated().any():
        raise ValueError("global rainfall or ENSO input contains duplicate months")
    climate = climate.set_index("date").sort_index()
    out = []
    for region, definition in region_config.items():
        part = rain.loc[rain.region.eq(region)].set_index("date").sort_index()
        if part.empty:
            raise ValueError(f"No rainfall observations for configured global region {region}")
        base = part.loc[(part.index.year >= int(baseline[0])) & (part.index.year <= int(baseline[1]))]
        climatology = base.groupby(base.index.month).rainfall_mm.mean()
        if climatology.isna().any() or len(climatology) != 12:
            raise ValueError(f"Incomplete 1981-2010 monthly climatology for {region}")
        part["rain_anom_mm"] = part.rainfall_mm - part.index.month.map(climatology).to_numpy()
        first_year, last_year = int(part.index.year.min()), int(part.index.year.max())
        for season in definition["seasons"]:
            months = [int(m) for m in season["months"]]
            wraps = bool(season["wraps_year"])
            for year in range(first_year, last_year + 1):
                outcome_dates = [pd.Timestamp(year - 1 if wraps and m >= 10 else year, m, 1) for m in months]
                outcome = part.reindex(outcome_dates)
                if outcome.rain_anom_mm.isna().any():
                    continue
                season_start = min(outcome_dates)
                predictor_dates = pd.date_range(season_start - pd.offsets.MonthBegin(enso_lead_months),
                                                season_start - pd.offsets.MonthBegin(1), freq="MS")
                roni = climate.roni.reindex(predictor_dates)
                if len(roni) != enso_lead_months or roni.isna().any():
                    continue
                roni_mean = float(roni.mean())
                phase = "El_Nino" if roni_mean >= threshold else "La_Nina" if roni_mean <= -threshold else "Neutral"
                out.append({"region": region, "season": season["name"], "season_year": year,
                            "season_start": str(season_start.date()), "season_end": str(max(outcome_dates).date()),
                            "season_rain_anom_mm": float(outcome.rain_anom_mm.sum()),
                            "preceding_roni_mean": roni_mean, "enso_phase": phase,
                            "n_rain_months": len(outcome), "n_enso_months": len(roni)})
    frame = pd.DataFrame(out)
    if frame.empty:
        raise ValueError("No complete global regional seasonal observations")
    frame = frame.sort_values(["region", "season", "season_year"]).reset_index(drop=True)
    frame["enso_episode_id"] = ""
    for (region, season), indexes in frame.groupby(["region", "season"], sort=False).groups.items():
        ordered = frame.loc[indexes].sort_values("season_year")
        episode = ordered.enso_phase.ne(ordered.enso_phase.shift()).cumsum()
        frame.loc[ordered.index, "enso_episode_id"] = [f"{region}:{season}:{int(e)}" for e in episode]
    return frame.sort_values(["region", "season_year", "season"]).reset_index(drop=True)


def summarize_global_rainfall(panel: pd.DataFrame, phases: list[str], min_episodes: int, q: float,
                              unit: str = "enso_episode") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Kruskal and phase contrasts; season-row mode is a non-independent sensitivity only."""
    if unit not in {"enso_episode", "season_row_sensitivity"}:
        raise ValueError(f"Unsupported rainfall comparison unit: {unit}")
    omnibus, pairs = [], []
    for (region, season), data in panel.groupby(["region", "season"], sort=True):
        if unit == "enso_episode":
            episodes = data.groupby(["enso_episode_id", "enso_phase"], as_index=False).agg(
                season_rain_anom_mm=("season_rain_anom_mm", "mean"), n_seasons=("season_year", "size"))
        else:
            episodes = data[["season_year", "enso_phase", "season_rain_anom_mm"]].rename(
                columns={"season_year": "enso_episode_id"}).copy()
            episodes["n_seasons"] = 1
        groups = [g.season_rain_anom_mm.to_numpy(float) for phase, g in episodes.groupby("enso_phase") if phase in phases and len(g) >= min_episodes]
        enough = len(groups) >= 2
        test = kruskal(*groups) if enough else None
        omnibus.append({"region": region, "season": season, "n_seasons": len(data),
                        "n_elnino_units": int(episodes.enso_phase.eq("El_Nino").sum()),
                        "n_lanina_units": int(episodes.enso_phase.eq("La_Nina").sum()),
                        "n_neutral_units": int(episodes.enso_phase.eq("Neutral").sum()),
                        "kruskal_statistic": float(test.statistic) if test else np.nan,
                        "pvalue": float(test.pvalue) if test else np.nan,
                        "inference_unit": unit,
                        "status": ("episode_level_estimable" if unit == "enso_episode" else "nonindependent_season_row_sensitivity") if test else "inconclusive_minimum_group_size_not_met"})
        neutral = episodes.loc[episodes.enso_phase.eq("Neutral"), "season_rain_anom_mm"].to_numpy(float)
        for phase in ("El_Nino", "La_Nina"):
            exposed = episodes.loc[episodes.enso_phase.eq(phase), "season_rain_anom_mm"].to_numpy(float)
            test_pair = mannwhitneyu(exposed, neutral, alternative="two-sided", method="auto") if len(exposed) >= min_episodes and len(neutral) >= min_episodes else None
            pairs.append({"region": region, "season": season, "phase": phase,
                          "median_anomaly_mm": float(np.median(exposed)) if len(exposed) else np.nan,
                          "neutral_median_anomaly_mm": float(np.median(neutral)) if len(neutral) else np.nan,
                          "median_difference_mm": float(np.median(exposed) - np.median(neutral)) if len(exposed) and len(neutral) else np.nan,
                          "n_phase_units": len(exposed), "n_neutral_units": len(neutral),
                          "pvalue": float(test_pair.pvalue) if test_pair else np.nan,
                          "inference_unit": unit,
                          "status": ("episode_level_estimable" if unit == "enso_episode" else "nonindependent_season_row_sensitivity") if test_pair else "inconclusive_minimum_group_size_not_met"})
    omnibus_frame = pd.DataFrame(omnibus)
    if not omnibus_frame.empty:
        omnibus_frame["pvalue_bh"] = bh_fdr(omnibus_frame.pvalue.fillna(1).tolist(), q)
        omnibus_frame["fdr_family_tests"] = len(omnibus_frame)
    pair_frame = pd.DataFrame(pairs)
    if not pair_frame.empty:
        pair_frame["pvalue_bh"] = bh_fdr(pair_frame.pvalue.fillna(1).tolist(), q)
        pair_frame["fdr_family_tests"] = len(pair_frame)
    return omnibus_frame, pair_frame


def summarize_global_crops(annual: pd.DataFrame, crops: list[str], threshold: float, q: float) -> pd.DataFrame:
    """Compare global yield anomalies by annual-mean RONI phase and continuous rank association."""
    data = annual.loc[annual.area.eq("World") & annual.element.eq("Yield") & annual.crop.isin(crops)].copy()
    data = data.dropna(subset=["yield_anom_pct", "annual_mean_roni"])
    data["phase"] = np.select([data.annual_mean_roni.ge(threshold), data.annual_mean_roni.le(-threshold)],
                              ["El_Nino", "La_Nina"], default="Neutral")
    rows = []
    for crop in crops:
        item = data.loc[data.crop.eq(crop)].sort_values("year").copy()
        episode = item.phase.ne(item.phase.shift()).cumsum()
        item["phase_episode"] = episode
        phase_episodes = item.groupby(["phase_episode", "phase"], as_index=False).agg(
            annual_mean_roni=("annual_mean_roni", "mean"), yield_anom_pct=("yield_anom_pct", "mean"),
            n_years_in_episode=("year", "size"))
        rho, p = spearmanr(phase_episodes.annual_mean_roni, phase_episodes.yield_anom_pct) if len(phase_episodes) >= 10 else (np.nan, np.nan)
        rows.append({"crop": crop, "test": "spearman_enso_episode_roni_vs_yield_anomaly", "spearman_rho": rho,
                     "pvalue": p, "n_years": len(item), "n_enso_episodes": len(phase_episodes),
                     "period_start": int(item.year.min()) if len(item) else np.nan,
                     "period_end": int(item.year.max()) if len(item) else np.nan, "status": "episode_level_exploratory" if len(phase_episodes) >= 10 else "inconclusive_fewer_than_10_episodes"})
        neutral = phase_episodes.loc[phase_episodes.phase.eq("Neutral"), "yield_anom_pct"].to_numpy(float)
        for phase in ("El_Nino", "La_Nina"):
            exposed = phase_episodes.loc[phase_episodes.phase.eq(phase), "yield_anom_pct"].to_numpy(float)
            test = mannwhitneyu(exposed, neutral, alternative="two-sided", method="auto") if len(exposed) >= 3 and len(neutral) >= 3 else None
            rows.append({"crop": crop, "test": f"{phase}_vs_neutral_rank", "phase": phase,
                         "exposed_median_yield_anom_pct": float(np.median(exposed)) if len(exposed) else np.nan,
                         "neutral_median_yield_anom_pct": float(np.median(neutral)) if len(neutral) else np.nan,
                         "pvalue": float(test.pvalue) if test else np.nan, "n_years": len(item),
                         "n_exposed_episodes": len(exposed), "n_neutral_episodes": len(neutral), "status": "annual_mean_roni_episode_level" if test else "inconclusive_small_phase_group"})
    output = pd.DataFrame(rows)
    output["pvalue_bh"] = np.nan
    for family, indices in output.groupby("test").groups.items():
        output.loc[indices, "pvalue_bh"] = bh_fdr(output.loc[indices, "pvalue"].fillna(1).tolist(), q)
        output.loc[indices, "fdr_family_tests"] = len(indices)
    return output


def global_commodity_lags(monthly: pd.DataFrame, variables: list[str], max_lag: int, max_ar: int, q: float,
                          oil_control: str, hac_lags: int) -> pd.DataFrame:
    """Prewhitened lag correlations plus oil-adjusted HAC lag regressions."""
    data = monthly.copy()
    data["date"] = pd.to_datetime(data.date)
    data = data.set_index("date").sort_index()
    rows = []
    for variable in variables:
        if variable not in data:
            raise ValueError(f"Configured commodity series missing: {variable}")
        price_yoy = data[variable].pct_change(12, fill_method=None) * 100
        ccf = cross_correlation_table(data.roni, price_yoy, max_lag=max_lag, max_ar=max_ar)
        ccf["commodity"] = variable
        ccf["response_series"] = f"{variable}_YoY_percent_change"
        oil = pd.to_numeric(data[oil_control], errors="coerce")
        betas, pvalues, lower, upper, sample_sizes = [], [], [], [], []
        for lag in range(max_lag + 1):
            response = price_yoy.shift(-lag).rename("future_price_yoy")
            response_month = ((data.index.month - 1 + lag) % 12) + 1
            season = pd.get_dummies(response_month, prefix="response_month", drop_first=True, dtype=float)
            season.index = data.index
            controls = pd.concat([data.roni.rename("roni"), oil.rename("oil_yoy_control"), season], axis=1)
            model_data = pd.concat([response, controls], axis=1).dropna()
            if len(model_data) <= hac_lags + season.shape[1] + 5:
                betas.append(np.nan); pvalues.append(np.nan); lower.append(np.nan); upper.append(np.nan); sample_sizes.append(len(model_data))
                continue
            exog = sm.add_constant(model_data.drop(columns="future_price_yoy"), has_constant="add")
            fit = sm.OLS(model_data.future_price_yoy, exog).fit(cov_type="HAC", cov_kwds={"maxlags": hac_lags})
            ci = fit.conf_int().loc["roni"]
            betas.append(float(fit.params.roni)); pvalues.append(float(fit.pvalues.roni))
            lower.append(float(ci.iloc[0])); upper.append(float(ci.iloc[1])); sample_sizes.append(len(model_data))
        ccf["oil_controlled_roni_beta"] = betas
        ccf["oil_controlled_ci_low_95"] = lower
        ccf["oil_controlled_ci_high_95"] = upper
        ccf["oil_controlled_pvalue_hac"] = pvalues
        ccf["oil_controlled_n"] = sample_sizes
        ccf["oil_control"] = oil_control
        ccf["oil_controlled_beta_unit"] = "percentage points YoY per degree_C RONI"
        rows.append(ccf)
    output = pd.concat(rows, ignore_index=True)
    output["pvalue_bh"] = bh_fdr(output.pvalue_approx.fillna(1).tolist(), q)
    output["fdr_family_tests"] = len(output)
    output["oil_controlled_pvalue_bh"] = bh_fdr(output.oil_controlled_pvalue_hac.fillna(1).tolist(), q)
    output["oil_controlled_fdr_family_tests"] = len(output)
    return output
