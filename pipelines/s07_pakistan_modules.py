"""Phase 7: Pakistan drought, flood, crop, and registered seasonal modules."""
from __future__ import annotations

import hashlib
import json

import matplotlib
matplotlib.use("Agg", force=True)
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from climate_domino.analysis.pakistan import (
    build_crop_associations, build_early_warning, build_seasonal_rainfall_panel,
    extract_drought_events, fit_h1_seasonal_slopes, fit_h2_phase_asymmetry,
    fit_h3_region_heterogeneity,
)
from climate_domino.models.var import headline_cpi_yoy
from climate_domino.reporting.registry import register_result

STAGE = "s07_pakistan_modules"
INPUTS = ("data/processed/monthly_master.parquet", "data/processed/pakistan_rainfall_spi_monthly.parquet", "data/processed/annual_master.parquet")
TABLES = {
    "T-PAK-01": "pakistan_seasonal_rainfall_panel.csv",
    "T-PAK-02": "pakistan_h1_seasonal_enso_slopes.csv",
    "T-PAK-03": "pakistan_h1_season_interactions.csv",
    "T-PAK-04": "pakistan_h2_phase_asymmetry.csv",
    "T-PAK-05": "pakistan_h3_regional_heterogeneity.csv",
    "T-PAK-06": "pakistan_spi3_drought_events.csv",
    "T-PAK-07": "pakistan_enso_early_warning_episodes.csv",
    "T-PAK-08": "pakistan_enso_early_warning_metrics.csv",
    "T-PAK-09": "pakistan_crop_yield_associations.csv",
    "T-PAK-10": "pakistan_flood_counterfactual.csv",
}
FIGURES = ("F-PAK-01", "F-PAK-02", "F-PAK-03")
OUTPUTS = tuple([f"results/tables/{v}" for v in TABLES.values()] + [f"results/figures/{v}.png" for v in FIGURES] + ["results/registry.json"])


def _fingerprint(settings) -> str:
    h = hashlib.sha256(json.dumps(settings.analysis["phase7"], sort_keys=True).encode())
    for rel in (*INPUTS, "pipelines/s07_pakistan_modules.py", "src/climate_domino/analysis/pakistan.py", "src/climate_domino/models/var.py"):
        path = settings.root / rel
        if not path.is_file():
            raise FileNotFoundError(f"Phase 7 input missing: {path}")
        h.update(path.read_bytes())
    return h.hexdigest()


def _flood_counterfactual(monthly: pd.DataFrame, events: list[str], horizon: int, lag: int,
                          replications: int, block: int, seed: int) -> pd.DataFrame:
    data = monthly.copy()
    data["date"] = pd.to_datetime(data.date)
    headline, _ = headline_cpi_yoy(data)
    data["headline_cpi_yoy_pct"] = headline.reindex(pd.to_datetime(data.date)).to_numpy()
    rows = []
    rng = np.random.default_rng(seed)
    for event_text in events:
        event = pd.Timestamp(event_text + "-01")
        for variable in ("food_cpi_yoy_pct", "headline_cpi_yoy_pct"):
            series = data.set_index("date")[variable].dropna().sort_index()
            historical_errors = (series - series.shift(lag)).loc[lambda x: x.index < event].dropna().to_numpy()
            future_dates = pd.date_range(event, periods=horizon, freq="MS")
            for step, date in enumerate(future_dates):
                actual = series.get(date, np.nan)
                baseline = series.get(date - pd.DateOffset(months=lag), np.nan)
                n_err = len(historical_errors)
                lo = hi = np.nan
                if n_err >= block:
                    # Circular moving blocks of pre-event seasonal-naive residuals.
                    draws = np.empty(replications)
                    for b in range(replications):
                        ix = (rng.integers(0, n_err) + np.arange(block)) % n_err
                        draws[b] = historical_errors[ix].mean()
                    lo, hi = np.quantile(draws, [0.025, 0.975])
                rows.append({"event_month": event_text, "variable": variable, "relative_month": step,
                             "date": str(date.date()), "actual_yoy_pct": actual, "seasonal_naive_benchmark_yoy_pct": baseline,
                             "abnormal_vs_benchmark_pp": actual - baseline if pd.notna(actual) and pd.notna(baseline) else np.nan,
                             "pre_event_error_n": n_err, "counterfactual_residual_mean_ci_low": lo,
                             "counterfactual_residual_mean_ci_high": hi,
                             "status": "descriptive_benchmark_not_causal_counterfactual" if n_err >= block else "uncertainty_not_estimable_insufficient_pre_event_residuals"})
    return pd.DataFrame(rows)


def _plot_drought(events: pd.DataFrame, cfg: dict, source: str):
    fig, ax = plt.subplots(figsize=(11, 5))
    if not events.empty:
        colors = {"Pakistan":"#1b9e77", "Punjab":"#d95f02", "Sindh":"#7570b3", "Balochistan":"#e7298a", "Khyber_Pakhtunkhwa":"#66a61e", "Gilgit_Baltistan":"#e6ab02", "Azad_Kashmir":"#a6761d", "Islamabad":"#666666"}
        for i, region in enumerate(cfg["regions"]):
            subset = events.loc[events.region.eq(region)]
            for row in subset.itertuples(index=False):
                start, end = pd.Timestamp(row.start_date), pd.Timestamp(row.end_date)
                ax.plot([start, end], [i, i], lw=5, solid_capstyle="butt", color=colors.get(region, "#444444"))
        ax.set_yticks(range(len(cfg["regions"])), cfg["regions"])
    ax.set_title("Pakistan regional meteorological drought episodes (SPI-3 ≤ −1)")
    ax.set_xlabel("Month")
    ax.set_ylabel("Region [administrative unit]")
    ax.grid(axis="x", alpha=.2)
    takeaway = f"Continuous SPI-3 drought episodes use {len(events)} region-event records; the 1998–2002 overlap is flagged in the table."
    fig.text(.01, .01, f"Source: {source}. {takeaway}", fontsize=8)
    fig.tight_layout(rect=(0, .06, 1, 1))
    return fig, takeaway


def _plot_warning(metrics: pd.DataFrame, source: str):
    subset = metrics.loc[metrics.outcome.eq("drought")].copy()
    fig, ax = plt.subplots(figsize=(10, 5))
    if not subset.empty:
        labels = subset.phase_tested + " / " + subset.window_months.astype(str) + "m"
        vals = subset.sensitivity.to_numpy(float)
        err = np.vstack([vals - subset.sensitivity_ci_low_exact, subset.sensitivity_ci_high_exact - vals])
        ax.bar(np.arange(len(subset)), vals, color=["#d73027" if p == "El_Nino" else "#4575b4" for p in subset.phase_tested])
        ax.errorbar(np.arange(len(subset)), vals, yerr=err, fmt="none", ecolor="black", capsize=3)
        ax.set_xticks(np.arange(len(subset)), labels, rotation=35, ha="right")
    ax.set_ylim(0, 1)
    ax.set_title("Pakistan drought warning sensitivity by ENSO episode")
    ax.set_xlabel("ENSO phase and months ahead [episode level]")
    ax.set_ylabel("Sensitivity [share of episodes]")
    takeaway = "Exact binomial intervals are wide when episode counts are small; contingency metrics and corrected tests are in the registered table."
    fig.text(.01, .01, f"Source: {source}. {takeaway}", fontsize=8)
    fig.tight_layout(rect=(0, .06, 1, 1))
    return fig, takeaway


def _plot_flood(frame: pd.DataFrame, source: str):
    fig, ax = plt.subplots(figsize=(10, 5))
    data = frame.loc[frame.variable.eq("food_cpi_yoy_pct")]
    for event, group in data.groupby("event_month"):
        ax.plot(group.relative_month, group.actual_yoy_pct, marker="o", label=f"{event} actual")
        ax.plot(group.relative_month, group.seasonal_naive_benchmark_yoy_pct, linestyle="--", label=f"{event} seasonal naive")
    ax.axvline(0, color="black", lw=.8)
    ax.set_title("Pakistan food inflation around configured flood months")
    ax.set_xlabel("Months after event month [months]")
    ax.set_ylabel("Food CPI inflation [% YoY]")
    ax.legend(fontsize=8, ncol=2)
    takeaway = "Seasonal-naive lines are descriptive benchmarks; overlapping macro shocks prevent interpreting deviations as flood effects."
    fig.text(.01, .01, f"Source: {source}. {takeaway}", fontsize=8)
    fig.tight_layout(rect=(0, .06, 1, 1))
    return fig, takeaway


def _save_registry(settings, records: list[dict], fingerprint: str) -> None:
    path = settings.root / "results/registry.json"
    doc = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"schema_version": 1, "results": {}}
    results = doc.get("results", doc)
    results.update({r["id"]: r for r in records})
    fingerprints = doc.get("stage_fingerprints", {})
    fingerprints[STAGE] = fingerprint
    path.write_text(json.dumps({"schema_version": 1, "stage_fingerprints": fingerprints, "results": results}, indent=2) + "\n", encoding="utf-8")


def run(settings) -> None:
    cfg = settings.analysis["phase7"]
    monthly = pd.read_parquet(settings.root / INPUTS[0])
    rain = pd.read_parquet(settings.root / INPUTS[1])
    annual = pd.read_parquet(settings.root / INPUTS[2])
    region_cfg = cfg["regions"]
    panel = build_seasonal_rainfall_panel(rain, monthly, region_cfg, cfg["rainfall_seasons"], cfg["preceding_enso_months"])
    h1, interactions = fit_h1_seasonal_slopes(panel, region_cfg, int(cfg["hac_lags"]), float(cfg["fdr_q"]))
    h2 = fit_h2_phase_asymmetry(panel, region_cfg, int(cfg["hac_lags"]), float(cfg["fdr_q"]), int(cfg["min_enso_episodes_per_phase"]))
    h3 = fit_h3_region_heterogeneity(panel, region_cfg, float(cfg["fdr_q"]))
    droughts = extract_drought_events(rain, monthly, region_cfg, float(cfg["drought_spi3_threshold"]), tuple(cfg["historical_drought_period"]))
    episodes, warning, wet_cuts = build_early_warning(monthly, rain, ["El_Nino", "La_Nina"], cfg["warning_windows_months"],
        float(cfg["drought_spi3_threshold"]), float(cfg["wet_threshold_standard_deviations"]), tuple(cfg["climatology_base_period"]), float(cfg["fdr_q"]))
    crops = build_crop_associations(annual, cfg["crops"], float(cfg["drought_spi12_threshold"]), float(cfg["enso_threshold"]), float(cfg["fdr_q"]))
    flood = _flood_counterfactual(monthly, cfg["flood_event_months"], int(cfg["flood_event_horizon_months"]),
        int(cfg["flood_counterfactual_lag_months"]), int(cfg["flood_bootstrap_replications"]), int(cfg["flood_bootstrap_block_months"]), settings.random_seed)
    frames = {"T-PAK-01": panel, "T-PAK-02": h1, "T-PAK-03": interactions, "T-PAK-04": h2, "T-PAK-05": h3,
              "T-PAK-06": droughts, "T-PAK-07": episodes, "T-PAK-08": warning, "T-PAK-09": crops, "T-PAK-10": flood}
    tabdir, figdir = settings.root / "results/tables", settings.root / "results/figures"
    tabdir.mkdir(parents=True, exist_ok=True); figdir.mkdir(parents=True, exist_ok=True)
    records = []
    for result_id, frame in frames.items():
        rel = f"results/tables/{TABLES[result_id]}"
        frame.to_csv(settings.root / rel, index=False)
        records.append(register_result(result_id, "table", rel, STAGE,
            {"description": "Pakistan Phase 7 analysis; association and seasonal-naive benchmark only.", "source_note": "DWD GPCC v2025; NOAA CPC RONI; FAOSTAT; PBS and World Bank CPI", "fdr_q": cfg["fdr_q"]},
            len(frame), (str(monthly.date.min())[:10], str(monthly.date.max())[:10])))
    source = "DWD GPCC v2025 monthly rainfall; NOAA CPC RONI; PBS/World Bank CPI"
    figure_data = [("F-PAK-01", *_plot_drought(droughts, cfg, source)),
                   ("F-PAK-02", *_plot_warning(warning, source)),
                   ("F-PAK-03", *_plot_flood(flood, source))]
    for rid, fig, takeaway in figure_data:
        rel = f"results/figures/{rid}.png"
        fig.savefig(settings.root / rel, dpi=300, bbox_inches="tight", metadata={"Title": rid, "Description": takeaway})
        plt.close(fig)
        records.append(register_result(rid, "figure", rel, STAGE, {"source_note": source, "takeaway": takeaway, "dpi": 300}, None,
                                       (str(monthly.date.min())[:10], str(monthly.date.max())[:10])))
    records.append(register_result("S-PAK-01", "scalar", {"wet_thresholds_mm": wet_cuts}, STAGE,
                                   {"threshold_basis": "1981-2010 Pakistan rainfall anomaly sums"}, len(episodes), (str(monthly.date.min())[:10], str(monthly.date.max())[:10])))
    _save_registry(settings, records, _fingerprint(settings))


def check(settings) -> bool:
    root = settings.root
    try:
        if not all((root / p).is_file() and (root / p).stat().st_size for p in OUTPUTS):
            return False
        doc = json.loads((root / "results/registry.json").read_text(encoding="utf-8"))
        if doc.get("stage_fingerprints", {}).get(STAGE) != _fingerprint(settings):
            return False
        for rid, filename in TABLES.items():
            frame = pd.read_csv(root / "results/tables" / filename)
            if frame.empty or doc["results"][rid]["stage"] != STAGE:
                return False
        panel = pd.read_csv(root / "results/tables" / TABLES["T-PAK-01"])
        if panel.duplicated(["region", "season", "season_year"]).any():
            return False
        warning = pd.read_csv(root / "results/tables" / TABLES["T-PAK-08"])
        if int(warning.fdr_family_tests.iloc[0]) != len(warning):
            return False
        return True
    except (OSError, ValueError, KeyError, json.JSONDecodeError, pd.errors.ParserError):
        return False
