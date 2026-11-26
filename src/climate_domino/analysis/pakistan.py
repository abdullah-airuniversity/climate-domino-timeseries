"""Pre-registered Pakistan seasonal climate tests and event-study table builders."""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import binomtest, chi2, fisher_exact, kruskal, mannwhitneyu

from climate_domino.analysis.stationarity import bh_fdr


def _season_dates(year: int, season: str, months: dict[str, list[int]]) -> list[pd.Timestamp]:
    values = []
    for month in months[season]:
        actual_year = year - 1 if season == "Rabi" and month == 12 else year
        values.append(pd.Timestamp(actual_year, month, 1))
    return values


def build_seasonal_rainfall_panel(
    rainfall: pd.DataFrame,
    monthly: pd.DataFrame,
    regions: list[str],
    rainfall_seasons: dict[str, list[int]],
    preceding_enso_months: dict[str, list[int]],
) -> pd.DataFrame:
    """Aggregate monthly anomalies to fixed Kharif/Rabi seasons and preceding RONI windows."""
    rain = rainfall.copy()
    climate = monthly.copy()
    rain["date"] = pd.to_datetime(rain.date, errors="raise")
    climate["date"] = pd.to_datetime(climate.date, errors="raise")
    if rain.duplicated(["region", "date"]).any() or climate.date.duplicated().any():
        raise ValueError("monthly climate input has duplicate region-date or date keys")
    climate = climate.set_index("date")
    phase_key = climate["enso_phase"].fillna("Unknown").astype(str)
    climate["enso_episode_id"] = phase_key.ne(phase_key.shift()).cumsum()
    by_region = {name: group.set_index("date").sort_index() for name, group in rain.groupby("region")}
    missing = sorted(set(regions) - set(by_region))
    if missing:
        raise ValueError(f"configured Pakistan rainfall regions are absent: {missing}")
    first_year = max(int(rain.date.dt.year.min()), int(climate.index.year.min()))
    last_year = min(int(rain.date.dt.year.max()), int(climate.index.year.max()))
    rows = []
    for region in regions:
        region_frame = by_region[region]
        for season in rainfall_seasons:
            for year in range(first_year, last_year + 1):
                outcome_dates = _season_dates(year, season, rainfall_seasons)
                outcome_months = region_frame.reindex(outcome_dates)
                predictor_year = year - 1 if season == "Rabi" else year
                pred_months = [pd.Timestamp(predictor_year, m, 1) for m in preceding_enso_months[season]]
                roni_months = climate["roni"].reindex(pred_months)
                if outcome_months["rain_anom_mm"].isna().any() or roni_months.isna().any():
                    continue
                if len(outcome_months) != len(rainfall_seasons[season]):
                    continue
                phase_mean = float(roni_months.mean())
                phase = "El_Nino" if phase_mean >= 0.5 else "La_Nina" if phase_mean <= -0.5 else "Neutral"
                matching = climate.reindex(pred_months)
                matching = matching.loc[matching.enso_phase.eq(phase)]
                phase_id = int(matching.enso_episode_id.mode().iloc[0]) if not matching.empty else -1
                rows.append({
                    "region": region,
                    "season": season,
                    "season_year": year,
                    "season_start": str(min(outcome_dates).date()),
                    "season_end": str(max(outcome_dates).date()),
                    "season_rain_anom_mm": float(outcome_months["rain_anom_mm"].sum()),
                    "preceding_roni_mean": phase_mean,
                    "preceding_enso_phase": phase,
                    "preceding_enso_episode_key": phase_id,
                    "n_rain_months": int(outcome_months["rain_anom_mm"].notna().sum()),
                    "n_enso_months": int(roni_months.notna().sum()),
                })
    output = pd.DataFrame(rows)
    if output.empty:
        raise ValueError("no complete Pakistan seasonal rainfall observations")
    return output.sort_values(["season_year", "season", "region"]).reset_index(drop=True)


def fit_h1_seasonal_slopes(panel: pd.DataFrame, regions: list[str], hac_lags: int, q: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Estimate preceding-season RONI slopes and season interactions with HAC errors."""
    rows, interactions = [], []
    for region in regions:
        data = panel.loc[panel.region.eq(region)].sort_values(["season_year", "season"]).copy()
        data["is_kharif"] = data.season.eq("Kharif").astype(float)
        data["roni_x_kharif"] = data.preceding_roni_mean * data.is_kharif
        X = sm.add_constant(data[["preceding_roni_mean", "is_kharif", "roni_x_kharif"]], has_constant="add")
        fit = sm.OLS(data.season_rain_anom_mm, X).fit(cov_type="HAC", cov_kwds={"maxlags": hac_lags})
        contrast = fit.t_test("preceding_roni_mean + roni_x_kharif = 0")
        for season, test in (("Rabi", fit.t_test("preceding_roni_mean = 0")), ("Kharif", contrast)):
            confidence = np.asarray(test.conf_int(), dtype=float).reshape(-1, 2)[0]
            rows.append({
                "region": region, "season": season,
                "effect_mm_per_roni_c": float(np.asarray(test.effect).squeeze()),
                "std_error": float(np.asarray(test.sd).squeeze()),
                "ci_low_95": float(confidence[0]),
                "ci_high_95": float(confidence[1]),
                "pvalue": float(np.asarray(test.pvalue).squeeze()),
                "n_season_observations": int(len(data)),
                "n_distinct_years": int(data.season_year.nunique()),
                "hac_lags": int(hac_lags),
            })
        interactions.append({"region": region, "interaction_effect": float(fit.params["roni_x_kharif"]),
                             "interaction_pvalue": float(fit.pvalues["roni_x_kharif"]),
                             "n_season_observations": int(len(data)), "hac_lags": int(hac_lags)})
    slopes = pd.DataFrame(rows)
    slopes["pvalue_bh"] = bh_fdr(slopes.pvalue.tolist(), q)
    slopes["fdr_family_tests"] = len(slopes)
    interaction_frame = pd.DataFrame(interactions)
    interaction_frame["interaction_pvalue_bh"] = bh_fdr(interaction_frame.interaction_pvalue.tolist(), q)
    interaction_frame["fdr_family_tests"] = len(interaction_frame)
    return slopes, interaction_frame


def fit_h2_phase_asymmetry(panel: pd.DataFrame, regions: list[str], hac_lags: int, q: float, min_episodes: int = 5) -> pd.DataFrame:
    """Compare El Niño/La Niña seasonal slopes against neutral using the registered mirror test."""
    rows = []
    for region in regions:
        for season in sorted(panel.season.unique()):
            data = panel.loc[panel.region.eq(region) & panel.season.eq(season)].copy()
            data["elnino"] = data.preceding_enso_phase.eq("El_Nino").astype(float)
            data["lanina"] = data.preceding_enso_phase.eq("La_Nina").astype(float)
            X = sm.add_constant(data[["elnino", "lanina"]], has_constant="add")
            fit = sm.OLS(data.season_rain_anom_mm, X).fit(cov_type="HAC", cov_kwds={"maxlags": hac_lags})
            test = fit.t_test("elnino + lanina = 0")
            confidence = np.asarray(test.conf_int(), dtype=float).reshape(-1, 2)[0]
            n_el = data.loc[data.preceding_enso_phase.eq("El_Nino"), "preceding_enso_episode_key"].nunique()
            n_la = data.loc[data.preceding_enso_phase.eq("La_Nina"), "preceding_enso_episode_key"].nunique()
            rows.append({"region": region, "season": season,
                         "el_nino_effect_mm": float(fit.params["elnino"]), "la_nina_effect_mm": float(fit.params["lanina"]),
                         "mirror_contrast_mm": float(np.asarray(test.effect).squeeze()),
                         "mirror_contrast_ci_low_95": float(confidence[0]),
                         "mirror_contrast_ci_high_95": float(confidence[1]),
                         "pvalue": float(np.asarray(test.pvalue).squeeze()),
                         "n_el_nino_seasons": int(data.elnino.sum()), "n_la_nina_seasons": int(data.lanina.sum()),
                         "n_el_nino_episodes": int(n_el), "n_la_nina_episodes": int(n_la),
                         "n_total": int(len(data)), "status": "confirmatory_episode_count_met" if min(n_el, n_la) >= min_episodes else "inconclusive_fewer_than_minimum_episodes"})
    output = pd.DataFrame(rows)
    output["pvalue_bh"] = bh_fdr(output.pvalue.tolist(), q)
    output["fdr_family_tests"] = len(output)
    return output


def fit_h3_region_heterogeneity(panel: pd.DataFrame, regions: list[str], q: float) -> pd.DataFrame:
    """Test whether region-specific preceding-RONI slopes differ by season, clustering by season-year."""
    rows = []
    for season in sorted(panel.season.unique()):
        data = panel.loc[panel.season.eq(season) & panel.region.isin(regions)].copy().reset_index(drop=True)
        region_levels = sorted(data.region.unique())
        region_dummies = pd.get_dummies(data.region, prefix="region", dtype=float).reindex(columns=[f"region_{r}" for r in region_levels], fill_value=0.0)
        x = pd.DataFrame(index=range(len(data)))
        x["const"] = 1.0
        for region in region_levels:
            x[f"slope_{region}"] = data.preceding_roni_mean * region_dummies[f"region_{region}"]
        x = pd.concat([x, region_dummies.iloc[:, 1:].reset_index(drop=True)], axis=1)
        fit = sm.OLS(data.season_rain_anom_mm.to_numpy(), x).fit(cov_type="cluster", cov_kwds={"groups": data.season_year.to_numpy()})
        slope_names = [f"slope_{r}" for r in region_levels]
        restrictions = []
        base = slope_names[0]
        for name in slope_names[1:]:
            vector = np.zeros(len(fit.params))
            vector[list(fit.params.index).index(name)] = 1
            vector[list(fit.params.index).index(base)] = -1
            restrictions.append(vector)
        restriction = np.vstack(restrictions)
        contrast = restriction @ fit.params.to_numpy()
        contrast_cov = restriction @ fit.cov_params().to_numpy() @ restriction.T
        rank = int(np.linalg.matrix_rank(contrast_cov))
        if rank == 0:
            statistic, pvalue = np.nan, np.nan
        else:
            statistic = float(contrast @ np.linalg.pinv(contrast_cov) @ contrast)
            pvalue = float(chi2.sf(statistic, rank))
        for region, term in zip(region_levels, slope_names, strict=True):
            ci = fit.conf_int().loc[term]
            rows.append({"season": season, "region": region, "region_slope_mm_per_roni_c": float(fit.params[term]),
                         "ci_low_95": float(ci.iloc[0]), "ci_high_95": float(ci.iloc[1]),
                         "region_slope_pvalue": float(fit.pvalues[term]),
                         "omnibus_pvalue": pvalue, "omnibus_statistic": statistic,
                         "omnibus_effective_df": rank, "omnibus_nominal_df": len(restrictions),
                         "omnibus_covariance_rank_deficient": rank < len(restrictions),
                         "n_region_year_observations": int(len(data)), "n_cluster_years": int(data.season_year.nunique()),
                         "fdr_family_tests": len(panel.season.unique())})
    output = pd.DataFrame(rows)
    output["region_slope_pvalue_bh"] = bh_fdr(output.region_slope_pvalue.tolist(), q)
    output["region_slope_fdr_family_tests"] = len(output)
    omnibus = output[["season", "omnibus_pvalue"]].drop_duplicates().copy()
    omnibus["omnibus_pvalue_bh"] = bh_fdr(omnibus.omnibus_pvalue.tolist(), q)
    return output.merge(omnibus, on=["season", "omnibus_pvalue"], validate="many_to_one")


def extract_drought_events(rainfall: pd.DataFrame, monthly: pd.DataFrame, regions: list[str], threshold: float,
                           historical_period: tuple[int, int]) -> pd.DataFrame:
    """Extract continuous regional SPI-3 drought episodes, preserving missing months as breaks."""
    climate = monthly.copy()
    climate["date"] = pd.to_datetime(climate.date)
    climate = climate.set_index("date")
    rows = []
    for region in regions:
        data = rainfall.loc[rainfall.region.eq(region)].copy()
        data["date"] = pd.to_datetime(data.date)
        data = data.sort_values("date").reset_index(drop=True)
        active: list[int] = []
        def emit(indices: list[int]) -> None:
            if not indices:
                return
            event = data.iloc[indices]
            start, end = pd.Timestamp(event.date.iloc[0]), pd.Timestamp(event.date.iloc[-1])
            spi = event.spi_3.astype(float)
            roni = climate["roni"].reindex(event.date).dropna()
            phases = climate["enso_phase"].reindex(event.date).dropna()
            season = "Kharif" if start.month in {6, 7, 8, 9} else "Rabi" if start.month in {12, 1, 2, 3} else "Other"
            rows.append({"region": region, "start_date": str(start.date()), "end_date": str(end.date()),
                         "duration_months": int(len(event)), "severity_spi_months": float((-spi).sum()),
                         "minimum_spi_3": float(spi.min()), "mean_rain_anom_mm": float(event.rain_anom_mm.mean()),
                         "onset_season": season, "mean_roni": float(roni.mean()) if len(roni) else np.nan,
                         "predominant_enso_phase": str(phases.mode().iloc[0]) if len(phases) else "unknown",
                         "historical_1998_2002": bool(start.year <= historical_period[1] and end.year >= historical_period[0]),
                         "n_spi_months": int(spi.notna().sum())})
        for idx, row in data.iterrows():
            is_drought = pd.notna(row.spi_3) and float(row.spi_3) <= threshold
            consecutive = bool(active) and (row.date.to_period("M") - data.loc[active[-1], "date"].to_period("M")).n == 1
            if is_drought:
                if active and not consecutive:
                    emit(active)
                    active = []
                active.append(idx)
            elif active:
                emit(active)
                active = []
        emit(active)
    return pd.DataFrame(rows)


def _episodes(monthly: pd.DataFrame) -> pd.DataFrame:
    data = monthly.sort_values("date").copy()
    phase = data["enso_phase"].fillna("Unknown").astype(str)
    change = phase.ne(phase.shift()).cumsum()
    rows = []
    for _, group in data.groupby(change):
        name = str(group.enso_phase.iloc[0])
        rows.append({"episode_id": len(rows) + 1, "phase": name,
                     "start_date": pd.Timestamp(group.date.iloc[0]), "end_date": pd.Timestamp(group.date.iloc[-1]),
                     "duration_months": int(len(group)), "mean_roni": float(group.roni.mean())})
    return pd.DataFrame(rows)


def _wet_threshold(rain_anom: pd.Series, dates: pd.Series, length: int, base_period: tuple[int, int]) -> float:
    data = pd.DataFrame({"date": pd.to_datetime(dates), "anom": rain_anom}).sort_values("date")
    baseline = data.loc[data.date.dt.year.between(*base_period)].set_index("date").anom
    totals = baseline.rolling(length, min_periods=length).sum().dropna()
    if len(totals) < 24:
        raise ValueError(f"insufficient {length}-month climatology windows for wet threshold")
    return float(totals.mean() + totals.std(ddof=1))


def build_early_warning(
    monthly: pd.DataFrame,
    rainfall: pd.DataFrame,
    phases: list[str],
    windows: list[int],
    drought_threshold: float,
    wet_threshold_sd: float,
    base_period: tuple[int, int],
    q: float,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[int, float]]:
    """Build ENSO-episode outcomes, contingency metrics, exact intervals and Fisher tests."""
    month = monthly.copy()
    month["date"] = pd.to_datetime(month.date)
    month = month.sort_values("date").reset_index(drop=True)
    nat = rainfall.loc[rainfall.region.eq("Pakistan")].copy()
    nat["date"] = pd.to_datetime(nat.date)
    nat = nat.sort_values("date").reset_index(drop=True)
    wet_cut = {window: _wet_threshold(nat.rain_anom_mm, nat.date, window, base_period) * wet_threshold_sd for window in windows}
    episode_frame = _episodes(month)
    episode_rows = []
    last_date = nat.date.max()
    rain_index = nat.set_index("date")
    for row in episode_frame.itertuples(index=False):
        record = {"episode_id": row.episode_id, "phase": row.phase, "start_date": str(row.start_date.date()),
                  "end_date": str(row.end_date.date()), "duration_months": row.duration_months, "mean_roni": row.mean_roni}
        for window in windows:
            future_dates = pd.date_range(row.end_date + pd.offsets.MonthBegin(1), periods=window, freq="MS")
            if future_dates.max() > last_date or not future_dates.isin(rain_index.index).all():
                record[f"drought_{window}m"] = np.nan
                record[f"wet_{window}m"] = np.nan
                continue
            future = rain_index.reindex(future_dates)
            record[f"drought_{window}m"] = bool((future.spi_3 <= drought_threshold).any())
            wet_sum = float(future.rain_anom_mm.sum())
            record[f"wet_anom_sum_{window}m"] = wet_sum
            record[f"wet_{window}m"] = bool(wet_sum >= wet_cut[window])
        episode_rows.append(record)
    episode_table = pd.DataFrame(episode_rows)
    metric_rows = []
    for phase in phases:
        for outcome in ("drought", "wet"):
            for window in windows:
                outcome_col = f"{outcome}_{window}m"
                data = episode_table.dropna(subset=[outcome_col]).copy()
                positive = data.phase.eq(phase)
                negative = data.phase.ne(phase)
                phase_results = data.loc[positive, outcome_col].astype(bool)
                other_results = data.loc[negative, outcome_col].astype(bool)
                n_pos, hits = len(phase_results), int(phase_results.sum())
                n_neg, false_alarms = len(other_results), int(other_results.sum())
                correct_negatives, misses = n_neg - false_alarms, n_pos - hits
                neutrals = data.loc[data.phase.eq("Neutral"), outcome_col].astype(bool)
                risk_diff = float(phase_results.mean() - neutrals.mean()) if len(neutrals) and len(phase_results) else np.nan
                if len(phase_results) and len(neutrals):
                    fisher_p = float(fisher_exact([[hits, misses], [int(neutrals.sum()), len(neutrals) - int(neutrals.sum())]], alternative="two-sided").pvalue)
                else:
                    fisher_p = np.nan
                ci = binomtest(hits, n_pos).proportion_ci(confidence_level=0.95, method="exact") if n_pos else None
                metric_rows.append({"phase_tested": phase, "outcome": outcome, "window_months": window,
                                    "hits": hits, "misses": misses, "false_alarms": false_alarms, "correct_negatives": correct_negatives,
                                    "sensitivity": hits / n_pos if n_pos else np.nan,
                                    "sensitivity_ci_low_exact": float(ci.low) if ci else np.nan,
                                    "sensitivity_ci_high_exact": float(ci.high) if ci else np.nan,
                                    "precision": hits / (hits + false_alarms) if hits + false_alarms else np.nan,
                                    "false_alarm_rate": false_alarms / (false_alarms + correct_negatives) if false_alarms + correct_negatives else np.nan,
                                    "n_phase_episodes": int(n_pos), "n_nonphase_episodes": int(n_neg),
                                    "n_neutral_episodes": int(len(neutrals)), "phase_minus_neutral_risk_difference": risk_diff,
                                    "fisher_pvalue_phase_vs_neutral": fisher_p, "window_outcome_cutoff": wet_cut[window] if outcome == "wet" else drought_threshold})
    metrics = pd.DataFrame(metric_rows)
    metrics["pvalue_bh"] = bh_fdr(metrics.fisher_pvalue_phase_vs_neutral.fillna(1.0).tolist(), q)
    metrics["fdr_family_tests"] = len(metrics)
    return episode_table, metrics, wet_cut


def build_crop_associations(annual: pd.DataFrame, crops: list[str], drought_threshold: float,
                            enso_threshold: float, q: float, min_exposed: int = 5) -> pd.DataFrame:
    """Rank-based annual crop yield-anomaly comparisons by drought, flood, and annual mean RONI phase."""
    data = annual.loc[annual.area.eq("Pakistan") & annual.element.eq("Yield") & annual.crop.isin(crops)].copy()
    data = data.dropna(subset=["yield_anom_pct"]).sort_values(["crop", "year"])
    rows = []
    for crop in crops:
        item = data.loc[data.crop.eq(crop)].copy()
        for exposure_name, exposed in (("spi12_drought_year", item.pakistan_mean_spi_12.le(drought_threshold)),
                                       ("flood_year", item.flood_dummy.eq(1.0))):
            exposed_values = item.loc[exposed, "yield_anom_pct"].to_numpy(dtype=float)
            control_values = item.loc[~exposed & item["flood_dummy"].notna(), "yield_anom_pct"].to_numpy(dtype=float) if exposure_name == "flood_year" else item.loc[~exposed & item.pakistan_mean_spi_12.notna(), "yield_anom_pct"].to_numpy(dtype=float)
            enough = len(exposed_values) >= 2 and len(control_values) >= 2
            test = mannwhitneyu(exposed_values, control_values, alternative="two-sided", method="auto") if enough else None
            rows.append({"crop": crop, "comparison": exposure_name,
                         "exposed_median_yield_anom_pct": float(np.median(exposed_values)) if len(exposed_values) else np.nan,
                         "control_median_yield_anom_pct": float(np.median(control_values)) if len(control_values) else np.nan,
                         "median_difference_pct_points": float(np.median(exposed_values) - np.median(control_values)) if len(exposed_values) and len(control_values) else np.nan,
                         "n_exposed_years": len(exposed_values), "n_control_years": len(control_values),
                         "pvalue": float(test.pvalue) if test else np.nan,
                         "status": "rank_test_descriptive_small_exposed_n" if len(exposed_values) < min_exposed else "rank_test_estimable" if enough else "not_estimable_insufficient_groups"})
        phase_frame = item.dropna(subset=["annual_mean_roni"]).copy()
        phase_frame["annual_mean_roni_phase"] = np.select(
            [phase_frame.annual_mean_roni.ge(enso_threshold), phase_frame.annual_mean_roni.le(-enso_threshold)],
            ["El_Nino", "La_Nina"], default="Neutral")
        groups = [g.yield_anom_pct.to_numpy(dtype=float) for _, g in phase_frame.groupby("annual_mean_roni_phase") if len(g)]
        test = kruskal(*groups) if len(groups) >= 2 else None
        rows.append({"crop": crop, "comparison": "annual_mean_roni_phase_kruskal",
                     "exposed_median_yield_anom_pct": np.nan, "control_median_yield_anom_pct": np.nan,
                     "median_difference_pct_points": np.nan, "n_exposed_years": int(phase_frame.annual_mean_roni_phase.eq("El_Nino").sum()),
                     "n_control_years": int(phase_frame.annual_mean_roni_phase.eq("Neutral").sum()),
                     "n_la_nina_years": int(phase_frame.annual_mean_roni_phase.eq("La_Nina").sum()),
                     "pvalue": float(test.pvalue) if test else np.nan,
                     "status": "exploratory_annual_mean_phase_no_persistence_rule"})
    output = pd.DataFrame(rows)
    output["pvalue_bh"] = np.nan
    for family, indices in output.groupby("comparison").groups.items():
        pvals = output.loc[indices, "pvalue"].fillna(1.0).tolist()
        output.loc[indices, "pvalue_bh"] = bh_fdr(pvals, q)
        output.loc[indices, "fdr_family_tests"] = len(indices)
    return output
