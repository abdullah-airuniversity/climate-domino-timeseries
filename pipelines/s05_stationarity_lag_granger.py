"""Phase 5 diagnostics for stationarity, prewhitened lags, and predictive precedence."""
from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd

from climate_domino.analysis.granger import granger_lag_test
from climate_domino.analysis.lagcorr import circular_shift_placebo, cross_correlation_table
from climate_domino.analysis.stationarity import bh_fdr, diagnose_stationarity
from climate_domino.reporting.registry import register_result

STAGE = "s05_stationarity_lag_granger"
INPUTS = ("data/processed/monthly_master.parquet",)
TABLES = {
    "T-ST-01": "stationarity_diagnostics.csv",
    "T-LAG-01": "cross_correlation_lags.csv",
    "T-LAG-02": "cross_correlation_placebos.csv",
    "T-LAG-03": "cross_correlation_peak_summary.csv",
    "T-GR-01": "granger_tests.csv",
}
TABLE_DESCRIPTIONS = {
    "T-ST-01": "ADF and KPSS unit-root/stationarity diagnostics for monthly variables; disagreements are explicit and determine the conservative first-difference primary transform.",
    "T-LAG-01": "Prewhitened cross-correlations at lags 0-24 months; approximate Student-t p-values receive Benjamini-Hochberg adjustment within each 25-lag link family. Confidence bands are approximate.",
    "T-LAG-02": "Descriptive circular-shift placebo peaks at predeclared 12, 24, and 36 month shifts; these rows are diagnostics, not inferential p-values.",
    "T-LAG-03": "Largest absolute prewhitened cross-correlation selected over lags 0-24 for each link, with approximate confidence band and within-link BH-adjusted p-value.",
    "T-GR-01": "Bivariate Granger predictive-precedence tests on transformed stationary series; AIC lag is primary, BIC is sensitivity, and both five-link p-value families receive BH adjustment. This is not causal identification.",
}
OUTPUTS = tuple([f"results/tables/{filename}" for filename in TABLES.values()] + ["results/registry.json"])


def _fingerprint(settings) -> str:
    digest = hashlib.sha256()
    cfg = settings.analysis["phase5"]
    digest.update(json.dumps(cfg, sort_keys=True).encode())
    for path in [settings.root / __file__, settings.root / "src/climate_domino/analysis/stationarity.py",
                 settings.root / "src/climate_domino/analysis/lagcorr.py", settings.root / "src/climate_domino/analysis/granger.py",
                 settings.root / "src/climate_domino/reporting/registry.py", *(settings.root / p for p in INPUTS)]:
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1 << 20), b""):
                digest.update(chunk)
    return digest.hexdigest()


def _monthly_series(frame: pd.DataFrame, name: str) -> pd.Series:
    series = frame.set_index("date")[name].astype(float)
    observed = series.dropna()
    if not observed.index.is_monotonic_increasing or observed.index.to_period("M").duplicated().any():
        raise ValueError(f"{name}: duplicate or unordered monthly observations")
    expected = pd.date_range(observed.index.min(), observed.index.max(), freq="MS")
    if not observed.index.equals(expected):
        raise ValueError(f"{name}: internal missing month; refusing to silently shorten or fill")
    return observed


def _stationary_transform(series: pd.Series, recommendation: str) -> tuple[pd.Series, str]:
    if recommendation == "evidence_consistent_with_stationarity":
        transformed, label = series, "level"
    else:
        transformed, label = series.diff().dropna(), "first_difference"
    if len(transformed) < 24:
        raise ValueError(f"{series.name}: insufficient data after {label}")
    return transformed, label


def _append_registry(settings, records: list[dict], fingerprint: str) -> None:
    path = settings.path("results") / "registry.json"
    doc = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"schema_version": 1, "results": {}}
    results = doc.get("results", doc)
    for record in records:
        results[record["id"]] = record
    fingerprints = doc.get("stage_fingerprints", {})
    fingerprints[STAGE] = fingerprint
    path.write_text(json.dumps({"schema_version": 1, "stage_fingerprints": fingerprints, "results": results}, indent=2) + "\n", encoding="utf-8")


def run(settings) -> None:
    """Generate diagnostics from processed monthly data; never fills missing observations."""
    config = settings.analysis["phase5"]
    frame = pd.read_parquet(settings.root / INPUTS[0])
    frame["date"] = pd.to_datetime(frame["date"], errors="raise")
    if frame.date.duplicated().any() or not frame.date.is_monotonic_increasing:
        raise ValueError("monthly master dates must be unique and increasing")

    raw = {name: _monthly_series(frame, name) for name in config["variables"]}
    diagnostics = [diagnose_stationarity(series, name, float(config["alpha"])) for name, series in raw.items()]
    diagnostic_map = {row["series"]: row for row in diagnostics}
    transformed = {}
    transform_rows = []
    for name, series in raw.items():
        values, label = _stationary_transform(series, str(diagnostic_map[name]["interpretation"]))
        transformed[name] = values
        transform_rows.append({"series": name, "transform_used_for_lag_tests": label})
    stationarity = pd.DataFrame(diagnostics).merge(pd.DataFrame(transform_rows), on="series", validate="one_to_one")

    lag_frames, placebo_frames, granger_rows, peak_rows = [], [], [], []
    for link in config["links"]:
        predictor, outcome = link["predictor"], link["outcome"]
        ccf = cross_correlation_table(transformed[predictor], transformed[outcome], int(config["max_lag_months"]), int(config["prewhiten_max_ar"]))
        ccf["link_id"], ccf["predictor"], ccf["outcome"] = link["id"], predictor, outcome
        ccf["p_adjusted_bh"] = bh_fdr(ccf["pvalue_approx"].fillna(1.0).tolist(), float(config["fdr_q"]))
        ccf["reject_fdr"] = ccf["p_adjusted_bh"] <= float(config["fdr_q"])
        ccf["tests_in_link_family"] = len(ccf)
        lag_frames.append(ccf)
        peak = ccf.loc[ccf["correlation"].abs().idxmax()]
        peak_rows.append({"link_id": link["id"], "predictor": predictor, "outcome": outcome,
                          "peak_lag_months": int(peak["lag_months"]), "correlation": float(peak["correlation"]),
                          "ci_low_approx": float(peak["ci_low_approx"]), "ci_high_approx": float(peak["ci_high_approx"]),
                          "pvalue_approx": float(peak["pvalue_approx"]), "p_adjusted_bh_within_link": float(peak["p_adjusted_bh"]),
                          "tests_in_link_family": int(peak["tests_in_link_family"]), "peak_selected_from_lags_0_to": int(config["max_lag_months"])})
        placebo = circular_shift_placebo(raw[predictor], raw[outcome], list(config["placebo_shift_months"]), int(config["max_lag_months"]))
        placebo["link_id"], placebo["predictor"], placebo["outcome"] = link["id"], predictor, outcome
        placebo_frames.append(placebo)
        try:
            test = granger_lag_test(transformed[predictor], transformed[outcome], int(config["granger_max_lag_months"]))
            granger_rows.append({"link_id": link["id"], "predictor": predictor, "outcome": outcome, **test, "status": "tested"})
        except ValueError as exc:
            granger_rows.append({"link_id": link["id"], "predictor": predictor, "outcome": outcome, "status": f"not_estimable: {exc}"})

    granger = pd.DataFrame(granger_rows)
    tested = granger[granger.status.eq("tested")].copy()
    if not tested.empty:
        tested["aic_pvalue_bh"] = bh_fdr(tested.aic_pvalue.tolist(), float(config["fdr_q"]))
        tested["bic_pvalue_bh"] = bh_fdr(tested.bic_pvalue.tolist(), float(config["fdr_q"]))
        tested["fdr_family_tests"] = len(tested)
        granger = granger.merge(tested[["link_id", "aic_pvalue_bh", "bic_pvalue_bh", "fdr_family_tests"]], on="link_id", how="left", validate="one_to_one")

    output_frames = {
        "T-ST-01": stationarity,
        "T-LAG-01": pd.concat(lag_frames, ignore_index=True),
        "T-LAG-02": pd.concat(placebo_frames, ignore_index=True),
        "T-LAG-03": pd.DataFrame(peak_rows),
        "T-GR-01": granger,
    }
    table_dir = settings.path("results") / "tables"
    table_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for result_id, table in output_frames.items():
        path = table_dir / TABLES[result_id]
        table.to_csv(path, index=False)
        dates = pd.to_datetime(frame.date)
        records.append(register_result(result_id, "table", f"results/tables/{TABLES[result_id]}", STAGE,
                                       {"description": TABLE_DESCRIPTIONS[result_id], "fdr_q": config["fdr_q"]},
                                       len(table), (dates.min().strftime("%Y-%m-%d"), dates.max().strftime("%Y-%m-%d"))))
    _append_registry(settings, records, _fingerprint(settings))


def check(settings) -> bool:
    """Validate result tables, registry entries, and the current input/config fingerprint."""
    root = settings.root
    if not all((root / path).is_file() and (root / path).stat().st_size > 0 for path in OUTPUTS):
        return False
    try:
        doc = json.loads((root / "results/registry.json").read_text(encoding="utf-8"))
        if doc.get("stage_fingerprints", {}).get(STAGE) != _fingerprint(settings):
            return False
        results = doc["results"]
        for result_id, relative in TABLES.items():
            if results[result_id]["stage"] != STAGE or results[result_id]["payload"] != f"results/tables/{relative}":
                return False
            if pd.read_csv(root / "results/tables" / relative).empty:
                return False
        return True
    except (OSError, ValueError, KeyError, json.JSONDecodeError, pd.errors.ParserError):
        return False
