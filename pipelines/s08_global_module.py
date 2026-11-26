"""Phase 8: global rainfall, crop-yield, and commodity-price module."""
from __future__ import annotations

import hashlib
import json

import matplotlib
matplotlib.use("Agg", force=True)
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from climate_domino.analysis.global_module import (
    build_global_season_panel, global_commodity_lags,
    summarize_global_crops, summarize_global_rainfall,
)
from climate_domino.data.sources.gpcc import aggregate_gpcc_global_boxes
from climate_domino.reporting.registry import register_result

STAGE = "s08_global_module"
GPCC_DIR = "data/raw/gpcc_v2025"
INPUTS = ("data/processed/monthly_master.parquet", "data/processed/annual_master.parquet",
          "data/processed/pakistan_rainfall_spi_monthly.parquet", GPCC_DIR)
TABLES = {
    "T-GLB-01": "global_regional_rainfall_monthly.csv",
    "T-GLB-02": "global_regional_seasonal_panel.csv",
    "T-GLB-03": "global_rainfall_phase_omnibus.csv",
    "T-GLB-04": "global_rainfall_phase_comparisons.csv",
    "T-GLB-05": "global_crop_yield_associations.csv",
    "T-GLB-06": "global_commodity_enso_lags.csv",
    "T-GLB-07": "global_rainfall_season_row_sensitivity.csv",
    "T-GLB-08": "global_rainfall_season_row_pairwise_sensitivity.csv",
}
FIGURES = ("F-GLB-01", "F-GLB-02", "F-GLB-03")
OUTPUTS = tuple([f"results/tables/{name}" for name in TABLES.values()]
                + [f"results/figures/{name}.png" for name in FIGURES]
                + ["results/registry.json"])


def _fingerprint(settings) -> str:
    cfg = settings.analysis["phase8"]
    h = hashlib.sha256(json.dumps(cfg, sort_keys=True).encode())
    h.update(json.dumps(settings.regions["global_comparison"], sort_keys=True).encode())
    for relative in ("pipelines/s08_global_module.py", "src/climate_domino/analysis/global_module.py",
                     "src/climate_domino/data/sources/gpcc.py", *INPUTS[:3]):
        path = settings.root / relative
        if not path.is_file():
            raise FileNotFoundError(f"Phase 8 input missing: {path}")
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1 << 20), b""):
                h.update(chunk)
    for path in sorted((settings.root / GPCC_DIR).glob("*.nc.gz")):
        h.update(path.name.encode())
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1 << 20), b""):
                h.update(chunk)
    return h.hexdigest()


def _plot_rainfall(pairs: pd.DataFrame, source: str):
    data = pairs.copy()
    fig, ax = plt.subplots(figsize=(10, 9))
    labels = data.region + " | " + data.season + " | " + data.phase.str.replace("_", " ")
    colors = data.phase.map({"El_Nino": "#d73027", "La_Nina": "#4575b4"}).fillna("#666666")
    ax.barh(np.arange(len(data)), data.median_difference_mm, color=colors)
    ax.axvline(0, color="black", lw=.8)
    ax.set_yticks(np.arange(len(data)), labels, fontsize=8)
    ax.invert_yaxis()
    ax.set_title("Regional seasonal rainfall anomaly by ENSO phase")
    ax.set_xlabel("Median phase minus neutral anomaly [mm/season]")
    ax.set_ylabel("Region, local season, and ENSO phase")
    takeaway = "Phase differences vary across regional seasons; rank-test p-values are BH-adjusted and small ENSO episode counts limit precision."
    fig.text(.01, .01, f"Source: {source}. Pakistan uses its national boundary; other regions use configured boxes, not crop-area polygons. {takeaway}", fontsize=8)
    fig.tight_layout(rect=(0, .08, 1, 1))
    return fig, takeaway


def _plot_crops(crops: pd.DataFrame, source: str):
    data = crops.loc[crops.test.isin(["El_Nino_vs_neutral_rank", "La_Nina_vs_neutral_rank"])].copy()
    fig, ax = plt.subplots(figsize=(10, 5))
    crop_order = list(data.crop.drop_duplicates())
    x = np.arange(len(crop_order))
    width = .36
    for offset, phase, color in ((-width / 2, "El_Nino", "#d73027"), (width / 2, "La_Nina", "#4575b4")):
        item = data.loc[data.phase.eq(phase)].set_index("crop").reindex(crop_order)
        ax.bar(x + offset, item.exposed_median_yield_anom_pct, width, label=phase.replace("_", " "), color=color)
    ax.axhline(0, color="black", lw=.8)
    ax.set_xticks(x, crop_order, rotation=20, ha="right")
    ax.set_title("World crop yield anomalies by annual-mean RONI phase")
    ax.set_xlabel("FAOSTAT crop")
    ax.set_ylabel("Median yield anomaly [% vs trailing 5-year baseline]")
    ax.legend()
    takeaway = "Annual-mean RONI phase groups are exploratory; rank comparisons do not establish climate effects on yields."
    fig.text(.01, .01, f"Source: {source}. {takeaway}", fontsize=8)
    fig.tight_layout(rect=(0, .06, 1, 1))
    return fig, takeaway


def _plot_commodities(lags: pd.DataFrame, max_lag: int, source: str):
    fig, ax = plt.subplots(figsize=(10, 5))
    for name, group in lags.groupby("commodity", sort=False):
        ax.plot(group.lag_months, group.correlation, marker="o", ms=3, label=name.replace("_usd_", " "))
    ax.axhline(0, color="black", lw=.8)
    ax.set_xlim(0, max_lag)
    ax.set_title("ENSO and global food commodity price changes")
    ax.set_xlabel("Months RONI precedes commodity price YoY change [months]")
    ax.set_ylabel("Prewhitened cross-correlation [unitless]")
    ax.legend(fontsize=8, ncol=2)
    takeaway = "Displayed lag correlations are exploratory; approximate white-noise p-values are BH-adjusted across all configured commodity-lag tests."
    fig.text(.01, .01, f"Source: {source}. {takeaway}", fontsize=8)
    fig.tight_layout(rect=(0, .06, 1, 1))
    return fig, takeaway


def _save_registry(settings, records: list[dict], fingerprint: str) -> None:
    path = settings.root / "results/registry.json"
    doc = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"schema_version": 1, "results": {}}
    results = doc.get("results", doc)
    results.update({record["id"]: record for record in records})
    fingerprints = doc.get("stage_fingerprints", {})
    fingerprints[STAGE] = fingerprint
    path.write_text(json.dumps({"schema_version": 1, "stage_fingerprints": fingerprints, "results": results}, indent=2) + "\n", encoding="utf-8")


def run(settings) -> None:
    """Extract configured GPCC regions and build all global comparison artifacts."""
    cfg = settings.analysis["phase8"]
    region_config = settings.regions["global_comparison"]["regions"]
    global_box_config = {name: definition for name, definition in region_config.items() if "bounds" in definition}
    archive_paths = sorted((settings.root / GPCC_DIR).glob("*.nc.gz"))
    dataset_cfg = settings.datasets["gpcc_v2025"]
    expected = 9 + len(pd.period_range(dataset_cfg["monthly_first_month"], dataset_cfg["last_month"], freq="M"))
    if len(archive_paths) != expected:
        raise FileNotFoundError(f"Global analysis requires {expected} GPCC archives, found {len(archive_paths)} in {GPCC_DIR}")
    regional = aggregate_gpcc_global_boxes(archive_paths, global_box_config)
    monthly = pd.read_parquet(settings.root / INPUTS[0])
    annual = pd.read_parquet(settings.root / INPUTS[1])
    pakistan = pd.read_parquet(settings.root / INPUTS[2])
    pakistan = pakistan.loc[pakistan.region.eq("Pakistan")].copy()
    pakistan["coverage_pct"] = 100.0 - pakistan.missing_pct.astype(float)
    pakistan["unit"] = "mm/month"
    pakistan["frequency"] = "monthly"
    pakistan["source_archive"] = "GPCC v2025 Pakistan national boundary aggregate"
    regional = pd.concat([regional, pakistan[["date", "region", "rainfall_mm", "n_region_cells", "n_valid_cells", "coverage_pct", "unit", "frequency", "source_archive"]].rename(columns={"n_region_cells": "n_land_cells"})], ignore_index=True)
    regional["date"] = pd.to_datetime(regional.date)
    regional = regional.sort_values(["region", "date"]).reset_index(drop=True)
    season_panel = build_global_season_panel(regional, monthly, region_config, tuple(cfg["rainfall_anomaly_baseline"]),
                                             float(cfg["enso_threshold"]), int(cfg["enso_lead_months"]))
    rain_omnibus, rain_pairs = summarize_global_rainfall(season_panel, ["El_Nino", "La_Nina", "Neutral"],
                                                         int(cfg["minimum_enso_episodes_per_phase"]), float(cfg["fdr_q"]))
    season_row_omnibus, season_row_pairs = summarize_global_rainfall(
        season_panel, ["El_Nino", "La_Nina", "Neutral"], int(cfg["minimum_enso_episodes_per_phase"]),
        float(cfg["fdr_q"]), unit="season_row_sensitivity")
    crops = summarize_global_crops(annual, list(cfg["crops"]), float(cfg["enso_threshold"]), float(cfg["fdr_q"]))
    commodity = global_commodity_lags(monthly, list(cfg["commodity_variables"]), int(cfg["commodity_max_lag_months"]),
                                      int(cfg["commodity_max_ar_lags"]), float(cfg["fdr_q"]),
                                      str(cfg["oil_control_variable"]), int(cfg["commodity_hac_lags"]))
    frames = {"T-GLB-01": regional, "T-GLB-02": season_panel, "T-GLB-03": rain_omnibus,
              "T-GLB-04": rain_pairs, "T-GLB-05": crops, "T-GLB-06": commodity,
              "T-GLB-07": season_row_omnibus, "T-GLB-08": season_row_pairs}
    table_dir, figure_dir = settings.root / "results/tables", settings.root / "results/figures"
    table_dir.mkdir(parents=True, exist_ok=True); figure_dir.mkdir(parents=True, exist_ok=True)
    source = "DWD GPCC Precipitation Analysis Monthly v2025 (0.5°); NOAA CPC RONI; FAOSTAT; World Bank Pink Sheet"
    records = []
    for result_id, frame in frames.items():
        relative = f"results/tables/{TABLES[result_id]}"
        frame.to_csv(settings.root / relative, index=False)
        if "date" in frame:
            start, end = str(pd.to_datetime(frame.date).min().date()), str(pd.to_datetime(frame.date).max().date())
        elif "year" in frame:
            start, end = str(int(frame.year.min())), str(int(frame.year.max()))
        elif "season_year" in frame:
            start, end = str(int(frame.season_year.min())), str(int(frame.season_year.max()))
        else:
            start, end = "1981", "2026"
        records.append(register_result(result_id, "table", relative, STAGE,
            {"source_note": source, "fdr_q": cfg["fdr_q"], "regional_boxes": region_config,
             "regional_boundary_note": settings.regions["global_comparison"]["source_note"]}, len(frame), (start, end)))
    for result_id, fig, takeaway in (("F-GLB-01", *_plot_rainfall(rain_pairs, source)),
                                     ("F-GLB-02", *_plot_crops(crops, source)),
                                     ("F-GLB-03", *_plot_commodities(commodity, int(cfg["commodity_max_lag_months"]), source))):
        relative = f"results/figures/{result_id}.png"
        fig.savefig(settings.root / relative, dpi=int(cfg["figure_dpi"]), bbox_inches="tight",
                    metadata={"Title": result_id, "Description": takeaway})
        plt.close(fig)
        records.append(register_result(result_id, "figure", relative, STAGE,
            {"source_note": source, "takeaway": takeaway, "dpi": int(cfg["figure_dpi"]),
             "region_boundary_note": settings.regions["global_comparison"]["source_note"]}, None,
            (str(regional.date.min())[:10], str(regional.date.max())[:10])))
    _save_registry(settings, records, _fingerprint(settings))


def check(settings) -> bool:
    """Verify registered global tables/figures, dates, unique keys, and input fingerprint."""
    root = settings.root
    try:
        if not all((root / path).is_file() and (root / path).stat().st_size > 0 for path in OUTPUTS):
            return False
        doc = json.loads((root / "results/registry.json").read_text(encoding="utf-8"))
        if doc.get("stage_fingerprints", {}).get(STAGE) != _fingerprint(settings):
            return False
        for result_id, filename in TABLES.items():
            frame = pd.read_csv(root / "results/tables" / filename)
            if frame.empty or doc["results"][result_id]["stage"] != STAGE:
                return False
        rainfall = pd.read_csv(root / "results/tables" / TABLES["T-GLB-01"])
        if rainfall.duplicated(["region", "date"]).any() or rainfall.coverage_pct.isna().any():
            return False
        dates = pd.to_datetime(rainfall.date)
        if dates.min() != pd.Timestamp("1981-01-01") or dates.max() != pd.Timestamp("2026-08-01"):
            return False
        lag = pd.read_csv(root / "results/tables" / TABLES["T-GLB-06"])
        expected_tests = len(settings.analysis["phase8"]["commodity_variables"]) * (int(settings.analysis["phase8"]["commodity_max_lag_months"]) + 1)
        if len(lag) != expected_tests or lag.fdr_family_tests.nunique() != 1 or int(lag.fdr_family_tests.iloc[0]) != expected_tests:
            return False
        if lag.oil_controlled_fdr_family_tests.nunique() != 1 or int(lag.oil_controlled_fdr_family_tests.iloc[0]) != expected_tests:
            return False
        primary_rain = pd.read_csv(root / "results/tables" / TABLES["T-GLB-03"])
        sensitivity_rain = pd.read_csv(root / "results/tables" / TABLES["T-GLB-07"])
        sensitivity_pairs = pd.read_csv(root / "results/tables" / TABLES["T-GLB-08"])
        if not primary_rain.inference_unit.eq("enso_episode").all():
            return False
        if not sensitivity_rain.inference_unit.eq("season_row_sensitivity").all() or not sensitivity_pairs.inference_unit.eq("season_row_sensitivity").all():
            return False
        return True
    except (OSError, ValueError, KeyError, json.JSONDecodeError, pd.errors.ParserError):
        return False
