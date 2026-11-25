"""Phase 4 EDA stage: build descriptive tables, STL decompositions, and figures."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg", force=True)
import matplotlib.pyplot as plt
import pandas as pd

from climate_domino.analysis.decomposition import stl_components
from climate_domino.analysis.eda import (
    correlation_matrix,
    extreme_observations,
    rainfall_monthly_profile,
    seasonal_rainfall_composites,
    summary_statistics,
)
from climate_domino.reporting.eda_plots import (
    plot_commodity_indices,
    plot_correlation,
    plot_crop_anomalies,
    plot_enso,
    plot_food_inflation,
    plot_rainfall_profile,
    plot_seasonal_composites,
    plot_spi_heatmap,
    plot_stl,
)
from climate_domino.reporting.registry import register_result

STAGE = "s04_eda"
INPUTS: tuple[str, ...] = (
    "data/processed/monthly_master.parquet",
    "data/processed/annual_master.parquet",
    "data/processed/pakistan_rainfall_spi_monthly.parquet",
)
TABLES: tuple[str, ...] = (
    "eda_summary_statistics.csv",
    "rainfall_monthly_profile.csv",
    "enso_seasonal_composites.csv",
    "monthly_correlations.csv",
    "stl_decompositions.csv",
    "eda_extreme_observations.csv",
)
OUTPUTS: tuple[str, ...] = tuple(
    [f"results/tables/{name}" for name in TABLES]
    + [f"results/figures/F-EDA-{i:02d}.png" for i in range(1, 11)]
    + ["results/registry.json"]
)


def _read_parquet(settings, relative: str) -> pd.DataFrame:
    path = settings.root / relative
    if not path.is_file():
        raise FileNotFoundError(f"Phase 4 input not found: {path}")
    return pd.read_parquet(path)


def _stage_fingerprint(settings) -> str:
    """Hash Phase 4 inputs, EDA config, and source code to invalidate stale outputs."""
    digest = hashlib.sha256()
    cfg = settings.analysis["eda"]
    digest.update(json.dumps({"eda": cfg, "enso_threshold": settings.analysis["enso_threshold"]}, sort_keys=True).encode("utf-8"))
    paths = [
        Path(__file__),
        settings.root / "src/climate_domino/analysis/eda.py",
        settings.root / "src/climate_domino/analysis/decomposition.py",
        settings.root / "src/climate_domino/reporting/eda_plots.py",
        settings.root / "src/climate_domino/reporting/registry.py",
        *(settings.root / relative for relative in INPUTS),
    ]
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(f"Phase 4 fingerprint input is missing: {path}")
        digest.update(path.name.encode("utf-8"))
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1 << 20), b""):
                digest.update(chunk)
    return digest.hexdigest()


def _save_registry(settings, additions: list[dict], fingerprint: str) -> None:
    path = settings.path("results") / "registry.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {"schema_version": 1, "results": {}}
    results = existing.get("results", existing)
    for record in additions:
        results[record["id"]] = record
    fingerprints = existing.get("stage_fingerprints", {})
    fingerprints[STAGE] = fingerprint
    payload = {"schema_version": 1, "stage_fingerprints": fingerprints, "results": results}
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _period(frame: pd.DataFrame, date_column: str = "date") -> tuple[str, str]:
    values = pd.to_datetime(frame[date_column], errors="coerce").dropna()
    return (values.min().strftime("%Y-%m-%d"), values.max().strftime("%Y-%m-%d"))


def run(settings) -> None:
    """Generate Phase 4 artifacts; descriptive outputs only, no hypothesis tests."""
    cfg = settings.analysis["eda"]
    fingerprint = _stage_fingerprint(settings)
    monthly = _read_parquet(settings, INPUTS[0])
    annual = _read_parquet(settings, INPUTS[1])
    rainfall = _read_parquet(settings, INPUTS[2])
    for frame in (monthly, rainfall):
        frame["date"] = pd.to_datetime(frame["date"], errors="raise")
    if monthly["date"].duplicated().any() or not monthly["date"].is_monotonic_increasing:
        raise ValueError("monthly_master must have a unique, increasing date index")
    if annual.duplicated(["area", "crop", "element", "year"]).any():
        raise ValueError("annual_master contains duplicate area/crop/element/year keys")

    source = cfg["source_notes"]
    stats = summary_statistics(monthly, annual, list(cfg["monthly_variables"]), list(cfg["annual_variables"]))
    rain_profile = rainfall_monthly_profile(rainfall)
    composites = seasonal_rainfall_composites(
        rainfall, monthly[["date", "roni"]], cfg["rainfall_seasons"],
        cfg["preceding_enso_months"], float(settings.analysis["enso_threshold"])
    )
    correlations = correlation_matrix(monthly, list(cfg["correlation_variables"]), int(cfg["correlation_min_periods"]))
    decompositions = []
    for item in cfg["stl_series"]:
        result = stl_components(
            monthly["date"], monthly[item["column"]],
            period=int(cfg["stl_period"]),
            minimum_observations=int(cfg["min_stl_months"]),
        )
        result.insert(1, "series", item["name"])
        result.insert(2, "unit", item["unit"])
        decompositions.append(result)
    stl_table = pd.concat(decompositions, ignore_index=True)
    outlier_cfg = cfg["outlier_review"]
    extremes = extreme_observations(
        monthly, annual, list(outlier_cfg["monthly_variables"]),
        list(outlier_cfg["annual_variables"]), dict(outlier_cfg["notes"]),
    )

    results_dir = settings.path("results")
    tables_dir = results_dir / "tables"
    figures_dir = results_dir / "figures"
    tables_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)
    table_frames = {
        "T-EDA-01": ("eda_summary_statistics.csv", stats, "Descriptive statistics by frequency; annual crop values grouped by area, crop, and element."),
        "T-EDA-02": ("rainfall_monthly_profile.csv", rain_profile, "Regional calendar-month rainfall summaries."),
        "T-EDA-03": ("enso_seasonal_composites.csv", composites, "Descriptive seasonal rainfall anomaly composites by preceding-season RONI phase."),
        "T-EDA-04": ("monthly_correlations.csv", correlations.reset_index(names="variable"), "Pairwise-complete monthly Pearson correlation matrix; descriptive only."),
        "T-EDA-05": ("stl_decompositions.csv", stl_table, "STL components for configured monthly series."),
        "T-EDA-06": ("eda_extreme_observations.csv", extremes, "Unmodified monthly/annual extrema with source-context review notes."),
    }
    period_monthly = _period(monthly)
    period_annual = (str(int(annual["year"].min())), str(int(annual["year"].max())))
    registry_records: list[dict] = []
    for result_id, (filename, frame, description) in table_frames.items():
        frame.to_csv(tables_dir / filename, index=False)
        if result_id == "T-EDA-01":
            frame_period = (period_annual[0], period_monthly[1])
        elif result_id == "T-EDA-02":
            frame_period = _period(rainfall)
        elif result_id == "T-EDA-03":
            frame_period = (str(int(composites.first_year.min())), str(int(composites.last_year.max())))
        elif result_id == "T-EDA-06":
            frame_period = (period_annual[0], period_monthly[1])
        else:
            frame_period = period_monthly
        registry_records.append(register_result(
            result_id, "table", f"results/tables/{filename}", STAGE,
            {"description": description}, len(frame), frame_period,
        ))

    ids = list(cfg["figure_ids"])
    commodity_variables = list(cfg["commodity_variables"])
    plot_jobs = [
        (plot_enso, (monthly, float(settings.analysis["enso_threshold"]), source["enso"]), int(monthly["roni"].notna().sum()), _period(monthly.loc[monthly["roni"].notna()]), {"series": "roni"}),
        (plot_rainfall_profile, (rain_profile, cfg["region_order"], source["rainfall"]), len(rain_profile), _period(rainfall), {"regions": cfg["region_order"]}),
        (plot_spi_heatmap, (rainfall, cfg["region_order"], float(cfg["drought_spi_threshold"]), float(cfg["spi_display_range"]), int(cfg["heatmap_tick_months"]), source["rainfall"]), len(rainfall), _period(rainfall), {"variable": "spi_3"}),
        (plot_seasonal_composites, (composites, source["rainfall"] + "; " + source["enso"]), len(composites), (str(int(composites.first_year.min())), str(int(composites.last_year.max()))), {"season_definitions": cfg["rainfall_seasons"]}),
        (plot_food_inflation, (monthly, cfg["flood_event_months"], source["food_cpi"]), int(monthly["food_cpi_yoy_pct"].notna().sum()), _period(monthly.loc[monthly["food_cpi_yoy_pct"].notna()]), {"series": "food_cpi_yoy_pct"}),
        (plot_commodity_indices, (monthly, commodity_variables, *cfg["commodity_index_base"], source["commodities"]), len(monthly), period_monthly, {"base_period": cfg["commodity_index_base"]}),
        (plot_crop_anomalies, (annual, source["crops"]), len(annual), period_annual, {"country": "Pakistan", "element": "Yield"}),
        (plot_correlation, (correlations, "Sources: " + "; ".join(source.values())), int(monthly[list(cfg["correlation_variables"])].notna().all(axis=1).sum()), _period(monthly.loc[monthly[list(cfg["correlation_variables"])].notna().all(axis=1)]), {"variables": cfg["correlation_variables"]}),
    ]
    for item in cfg["stl_series"]:
        parts = stl_table[stl_table["series"] == item["name"]].drop(columns=["series", "unit"])
        plot_jobs.append((plot_stl, (parts, item["name"], item["unit"], source[item["source_key"]]), len(parts), _period(parts), {"series": item["column"], "period": int(cfg["stl_period"])}))
    if len(plot_jobs) != len(ids):
        raise ValueError(f"Configured {len(ids)} figure IDs but generated {len(plot_jobs)} plot jobs")

    for result_id, (builder, args, n, period, params) in zip(ids, plot_jobs, strict=True):
        fig, takeaway = builder(*args)
        relative = f"results/figures/{result_id}.png"
        fig.savefig(settings.root / relative, dpi=int(cfg["dpi"]), bbox_inches="tight", metadata={"Title": result_id, "Description": takeaway})
        plt.close(fig)
        registry_records.append(register_result(
            result_id, "figure", relative, STAGE,
            {**params, "source_note": args[-1] if isinstance(args[-1], str) else "Configured source note", "takeaway": takeaway, "dpi": int(cfg["dpi"])},
            n, period,
        ))
    _save_registry(settings, registry_records, fingerprint)


def check(settings) -> bool:
    """Require all tables, ten PNGs, and traceable registry records."""
    root = settings.root
    expected = [root / rel for rel in OUTPUTS]
    if not all(path.is_file() and path.stat().st_size > 0 for path in expected):
        return False
    try:
        registry_document = json.loads((root / "results/registry.json").read_text(encoding="utf-8"))
        registry = registry_document["results"]
        configured_ids = list(settings.analysis["eda"]["figure_ids"])
        required_ids = configured_ids + [f"T-EDA-{i:02d}" for i in range(1, 7)]
        fingerprint_ok = registry_document.get("stage_fingerprints", {}).get(STAGE) == _stage_fingerprint(settings)
        return fingerprint_ok and all(result_id in registry for result_id in required_ids) and all(
            pd.read_csv(root / f"results/tables/{name}").shape[0] > 0 for name in TABLES
        )
    except (OSError, ValueError, KeyError, json.JSONDecodeError, pd.errors.ParserError):
        return False
