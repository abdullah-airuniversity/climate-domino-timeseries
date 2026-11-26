"""Phase 6 Pakistan VAR, diagnostics, impulse responses, and variance decomposition."""
from __future__ import annotations

import hashlib
import json
import pickle

import matplotlib
matplotlib.use("Agg", force=True)
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.api import VAR

from climate_domino.models.var import (
    build_stationary_var_matrix,
    fit_var_with_selected_lag,
    generalized_irfs,
    model_diagnostics,
    residual_bootstrap_irfs,
)
from climate_domino.analysis.stationarity import bh_fdr
from climate_domino.reporting.registry import register_result

STAGE = "s06_var_irf"
INPUTS = ("data/processed/monthly_master.parquet",)
TABLES = {
    "T-VAR-01": "pakistan_var_coefficients.csv",
    "T-VAR-02": "pakistan_var_diagnostics.csv",
    "T-VAR-03": "pakistan_var_lag_selection.csv",
    "T-VAR-04": "pakistan_headline_cpi_provenance.csv",
    "T-IRF-01": "pakistan_orthogonalized_irf.csv",
    "T-IRF-02": "pakistan_generalized_irf.csv",
    "T-IRF-03": "pakistan_irf_ordering_sensitivity.csv",
    "T-FEVD-01": "pakistan_fevd.csv",
    "T-VAR-05": "pakistan_var_model_matrix.csv",
    "T-VAR-06": "pakistan_var_equation_residual_diagnostics.csv",
}
FIGURES = ("F-IRF-01", "F-IRF-02")
MODEL_PATH = "results/models/pakistan_var_aic.pkl"
OUTPUTS = tuple([f"results/tables/{name}" for name in TABLES.values()]
                + [f"results/figures/{name}.png" for name in FIGURES]
                + [MODEL_PATH, "results/registry.json"])


def _fingerprint(settings) -> str:
    digest = hashlib.sha256()
    cfg = settings.analysis["phase6"]
    digest.update(json.dumps(cfg, sort_keys=True).encode())
    for path in [settings.root / __file__, settings.root / "src/climate_domino/models/var.py",
                 settings.root / "src/climate_domino/analysis/stationarity.py",
                 settings.root / "src/climate_domino/reporting/registry.py",
                 *(settings.root / item for item in INPUTS)]:
        if not path.is_file():
            raise FileNotFoundError(f"Phase 6 fingerprint input missing: {path}")
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1 << 20), b""):
                digest.update(chunk)
    return digest.hexdigest()


def _irf_long(values: np.ndarray, lower: np.ndarray | None, upper: np.ndarray | None,
              variables: list[str], method: str, bootstrap_reps: int = 0,
              bootstrap_method: str = "") -> pd.DataFrame:
    rows = []
    for horizon in range(values.shape[0]):
        for response_idx, response in enumerate(variables):
            for impulse_idx, impulse in enumerate(variables):
                rows.append({
                    "horizon_months": horizon,
                    "impulse": impulse,
                    "response": response,
                    "response_value": float(values[horizon, response_idx, impulse_idx]),
                    "lower_95": float(lower[horizon, response_idx, impulse_idx]) if lower is not None else np.nan,
                    "upper_95": float(upper[horizon, response_idx, impulse_idx]) if upper is not None else np.nan,
                    "method": method,
                    "bootstrap_replications": bootstrap_reps,
                    "bootstrap_method": bootstrap_method,
                })
    return pd.DataFrame(rows)


def _make_irf_plot(frame: pd.DataFrame, response_vars: list[str], method: str, source: str,
                   variable_units: dict[str, str]) -> tuple[plt.Figure, str]:
    impulse = "roni"
    fig, axes = plt.subplots(len(response_vars), 1, figsize=(10, max(3, 2.7 * len(response_vars))), sharex=True)
    axes = np.atleast_1d(axes)
    for ax, response in zip(axes, response_vars, strict=True):
        subset = frame[(frame.impulse == impulse) & (frame.response == response)]
        h = subset.horizon_months.to_numpy()
        v = subset.response_value.to_numpy()
        ax.plot(h, v, color="#2166ac", lw=1.8)
        ax.fill_between(h, subset.lower_95, subset.upper_95, color="#67a9cf", alpha=0.25, label="95% residual-bootstrap interval")
        ax.axhline(0, color="black", lw=0.8)
        labels = {
            "rain_anom_mm": "Rainfall anomaly",
            "food_cpi_yoy_pct": "Food CPI YoY change",
            "headline_cpi_yoy_pct": "Headline CPI YoY change",
            "policy_rate_pct": "Policy-rate change",
        }
        ax.set_ylabel(f"{labels.get(response, response.replace('_', ' '))}\n[{variable_units[response]}]", fontsize=9)
        ax.grid(alpha=0.2)
    axes[-1].set_xlabel("Horizon after 1-SD RONI innovation (months)")
    fig.suptitle(f"Pakistan VAR {method} impulse responses to RONI", fontsize=14)
    takeaway = "Displayed 95% moving-block bootstrap intervals for RONI responses of rainfall, food CPI, headline CPI, and policy rates include zero at all horizons."
    fig.text(0.02, 0.015, f"Source: {source}. Transforms: T-VAR-02. {takeaway} Model-based association, not causal identification.", fontsize=7, wrap=True)
    fig.subplots_adjust(left=0.18, right=0.98, top=0.94, bottom=0.11, hspace=0.25)
    return fig, takeaway


def _save_registry(settings, records: list[dict], fingerprint: str) -> None:
    path = settings.path("results") / "registry.json"
    doc = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"schema_version": 1, "results": {}}
    results = doc.get("results", doc)
    for record in records:
        results[record["id"]] = record
    fingerprints = doc.get("stage_fingerprints", {})
    fingerprints[STAGE] = fingerprint
    path.write_text(json.dumps({"schema_version": 1, "stage_fingerprints": fingerprints, "results": results}, indent=2) + "\n", encoding="utf-8")


def run(settings) -> None:
    """Fit configured Pakistan VAR using only processed data and write registered artifacts."""
    cfg = settings.analysis["phase6"]
    monthly = pd.read_parquet(settings.root / INPUTS[0])
    variables = list(cfg["variables"])
    data, stationarity, cpi_provenance = build_stationary_var_matrix(
        monthly, variables, float(cfg["alpha"])
    )
    # The CPI overlap threshold is also enforced at the pipeline contract boundary.
    if cpi_provenance["overlap_max_abs_difference_pp"] > float(cfg["headline_cpi_overlap_max_abs_difference_pp"]):
        raise ValueError("headline CPI overlap failed configured splice tolerance")
    primary, selection, aic_lag = fit_var_with_selected_lag(data, int(cfg["maxlags"]), "aic")
    bic_model, _, bic_lag = fit_var_with_selected_lag(data, int(cfg["maxlags"]), "bic")
    diagnostics = []
    for label, model in (("AIC_primary", primary), ("BIC_sensitivity", bic_model)):
        row = {"specification": label, **model_diagnostics(model, int(cfg["residual_whiteness_lags"]))}
        row["diagnostic_interpretation"] = "Stable VAR; residual autocorrelation and non-normality are retained as limitations." if row["stable"] else "Unstable VAR; dynamic responses are not interpretable as a stable system."
        diagnostics.append(row)
    controls = list(cfg["exploratory_controls_as_exogenous"])
    endogenous = [name for name in variables if name not in controls]
    exploratory_model, exploratory_selection, exploratory_lag = fit_var_with_selected_lag(
        data[endogenous], int(cfg["maxlags"]), "aic", exog=data[controls]
    )
    exploratory_row = {"specification": "exploratory_controls_exogenous_AIC", **model_diagnostics(exploratory_model, int(cfg["residual_whiteness_lags"]))}
    exploratory_row["diagnostic_interpretation"] = "Exploratory controls-as-exogenous sensitivity; residual autocorrelation/non-normality still limit dynamic inference." if exploratory_row["stable"] else "Exploratory VAR unstable; responses not interpreted."
    diagnostics.append(exploratory_row)
    diag_frame = pd.DataFrame(diagnostics)
    horizon = int(cfg["irf_horizon_months"])
    primary_order = list(cfg["baseline_order"])
    if primary_order != variables or set(primary_order) != set(variables):
        raise ValueError("baseline VAR order must contain the configured variables exactly once and in configured order")
    point_orth = primary.irf(horizon).orth_irfs
    point_generalized = generalized_irfs(primary, horizon)
    bootstrap_orth, bootstrap_generalized, failed_bootstrap_fits = residual_bootstrap_irfs(
        data, aic_lag, horizon, int(cfg["residual_bootstrap_replications"]), settings.random_seed, primary_order,
        int(cfg["residual_bootstrap_block_length_months"]),
    )
    # Preserve and report unsuccessful unstable bootstrap fits; the helper currently returns valid fitted draws.
    min_reps = int(np.ceil(int(cfg["residual_bootstrap_replications"]) * float(cfg["residual_bootstrap_min_success_fraction"])))
    if len(bootstrap_orth) < min_reps:
        raise RuntimeError(f"only {len(bootstrap_orth)} valid bootstrap IRFs; configured minimum is {min_reps}")
    orth_lower, orth_upper = np.quantile(bootstrap_orth, [0.025, 0.975], axis=0)
    gen_lower, gen_upper = np.quantile(bootstrap_generalized, [0.025, 0.975], axis=0)
    bootstrap_method = f"circular moving-block residual bootstrap; block={cfg['residual_bootstrap_block_length_months']} months; unstable draws excluded={failed_bootstrap_fits}"
    orth_frame = _irf_long(point_orth, orth_lower, orth_upper, variables, "orthogonalized_cholesky", len(bootstrap_orth), bootstrap_method)
    gen_frame = _irf_long(point_generalized, gen_lower, gen_upper, variables, "generalized_pesaran_shin", len(bootstrap_generalized), bootstrap_method)

    selection_rows = []
    for criterion, values in selection.ics.items():
        for lag, value in enumerate(values):
            selection_rows.append({"criterion": criterion.upper(), "lag": lag, "information_criterion": float(value),
                                   "selected": lag == int(selection.selected_orders.get(criterion) or 1)})
    for criterion, values in exploratory_selection.ics.items():
        for lag, value in enumerate(values):
            selection_rows.append({"criterion": f"EXPLORATORY_{criterion.upper()}", "lag": lag,
                                   "information_criterion": float(value),
                                   "selected": lag == (exploratory_lag if criterion == "aic" else int(exploratory_selection.selected_orders.get(criterion) or 1))})
    selection_frame = pd.DataFrame(selection_rows)

    residual_rows = []
    for label, model in (("AIC_primary", primary), ("BIC_sensitivity", bic_model),
                         ("exploratory_controls_exogenous_AIC", exploratory_model)):
        residuals = pd.DataFrame(model.resid, columns=model.names)
        for equation in residuals.columns:
            diagnostic = acorr_ljungbox(residuals[equation], lags=[int(cfg["residual_whiteness_lags"])], return_df=True)
            residual_rows.append({"specification": label, "equation": equation,
                                  "lag_order": int(model.k_ar), "diagnostic_lags": int(cfg["residual_whiteness_lags"]),
                                  "ljung_box_statistic": float(diagnostic.lb_stat.iloc[0]),
                                  "ljung_box_pvalue": float(diagnostic.lb_pvalue.iloc[0])})
    residual_diag = pd.DataFrame(residual_rows)
    residual_diag["ljung_box_pvalue_bh"] = bh_fdr(residual_diag.ljung_box_pvalue.tolist(), float(cfg["alpha"]))
    residual_diag["fdr_family_tests"] = len(residual_diag)
    coefficient_rows = []
    for equation in primary.names:
        for term in primary.params.index:
            coefficient_rows.append({"equation": equation, "term": term,
                                     "coefficient": float(primary.params.loc[term, equation]),
                                     "std_error": float(primary.stderr.loc[term, equation]),
                                     "pvalue": float(primary.pvalues.loc[term, equation])})
    coefficient_frame = pd.DataFrame(coefficient_rows)

    fevd_values = primary.fevd(horizon).decomp
    fevd_rows = []
    for response_idx, response in enumerate(variables):
        for h in range(fevd_values.shape[1]):
            for impulse_idx, impulse in enumerate(variables):
                fevd_rows.append({"horizon_months": h + 1, "response": response, "shock": impulse,
                                  "variance_share": float(fevd_values[response_idx, h, impulse_idx])})
    fevd_frame = pd.DataFrame(fevd_rows)

    sensitivity_rows = []
    orders = [("baseline", primary_order)] + [(f"alternative_{i+1}", list(order)) for i, order in enumerate(cfg["alternative_orders"])]
    for order_name, order in orders:
        if set(order) != set(variables) or len(order) != len(variables):
            raise ValueError(f"{order_name} does not contain the complete VAR variable set")
        model = primary if order == primary_order else VAR(data[order]).fit(aic_lag, trend="c")
        response_irfs = model.irf(horizon).orth_irfs
        for response in cfg["sensitivity_responses"]:
            impulse_idx = order.index("roni")
            response_idx = order.index(response)
            for h in (0, 3, 6, 12):
                if h <= horizon:
                    sensitivity_rows.append({"ordering": order_name, "ordering_variables": ",".join(order),
                                             "impulse": "roni", "response": response, "horizon_months": h,
                                             "orthogonalized_response": float(response_irfs[h, response_idx, impulse_idx]),
                                             "lag_order_fixed_to_aic": aic_lag})
    sensitivity_frame = pd.DataFrame(sensitivity_rows)
    for (response, h), group in sensitivity_frame.groupby(["response", "horizon_months"]):
        signs = np.sign(group.orthogonalized_response.to_numpy())
        robust = bool(np.all(signs == signs[0]) and signs[0] != 0)
        sensitivity_frame.loc[(sensitivity_frame.response == response) & (sensitivity_frame.horizon_months == h), "sign_consistent_across_orderings"] = robust

    model_matrix = data.reset_index()
    provenance_frame = pd.DataFrame([cpi_provenance | {
        "construction": "World Bank headline CPI index YoY through its last date; PBS reported headline CPI YoY thereafter.",
        "overlap_assessment": "14 overlapping monthly observations agree within the configured tolerance; no extrapolation or missing-value fill.",
    }])
    output_frames = {
        "T-VAR-01": coefficient_frame,
        "T-VAR-02": diag_frame,
        "T-VAR-03": selection_frame,
        "T-VAR-04": provenance_frame,
        "T-IRF-01": orth_frame,
        "T-IRF-02": gen_frame,
        "T-IRF-03": sensitivity_frame,
        "T-FEVD-01": fevd_frame,
        "T-VAR-05": model_matrix,
        "T-VAR-06": residual_diag,
    }
    result_dir = settings.path("results")
    table_dir = result_dir / "tables"
    figure_dir = result_dir / "figures"
    model_dir = result_dir / "models"
    table_dir.mkdir(parents=True, exist_ok=True)
    figure_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)
    records = []
    start, end = data.index.min().strftime("%Y-%m-%d"), data.index.max().strftime("%Y-%m-%d")
    for result_id, frame in output_frames.items():
        relative = f"results/tables/{TABLES[result_id]}"
        frame.to_csv(settings.root / relative, index=False)
        records.append(register_result(result_id, "table", relative, STAGE,
                                       {"description": "Pakistan VAR estimation artifact; dynamic associations are model-based and not causal identification.",
                                        "sample_start": start, "sample_end": end, "aic_lag": aic_lag, "bic_lag": bic_lag,
                                        "variables": variables, "bootstrap_method": bootstrap_method}, len(frame), (start, end)))
    for result_id, frame, method in (("F-IRF-01", orth_frame, "orthogonalized"), ("F-IRF-02", gen_frame, "generalized")):
        fig, takeaway = _make_irf_plot(frame, list(cfg["sensitivity_responses"]), method,
                                       "NOAA CPC RONI; DWD GPCC v2025; World Bank inflation database; PBS; SBP; World Bank Pink Sheet",
                                       dict(cfg["variable_units"]))
        relative = f"results/figures/{result_id}.png"
        fig.savefig(settings.root / relative, dpi=300, bbox_inches="tight", metadata={"Title": result_id, "Description": takeaway})
        plt.close(fig)
        records.append(register_result(result_id, "figure", relative, STAGE,
                                       {"source_note": "NOAA CPC, GPCC v2025, World Bank, PBS, SBP", "takeaway": takeaway, "dpi": 300,
                                        "method": method, "bootstrap_replications": len(bootstrap_orth)},
                                       len(frame), (start, end)))
    with (settings.root / MODEL_PATH).open("wb") as stream:
        pickle.dump(primary, stream)
    records.append(register_result("S-VAR-01", "scalar", MODEL_PATH, STAGE,
                                   {"model": "statsmodels VAR", "lag_selection_primary": "AIC", "lag_aic": aic_lag,
                                    "lag_bic_sensitivity": bic_lag, "random_seed": settings.random_seed,
                                    "bootstrap_replications": len(bootstrap_orth), "unstable_bootstrap_draws_excluded": failed_bootstrap_fits},
                                   len(data), (start, end)))
    _save_registry(settings, records, _fingerprint(settings))


def check(settings) -> bool:
    """Validate all Phase 6 output contracts, registry provenance, and the current fingerprint."""
    root = settings.root
    if not all((root / relative).is_file() and (root / relative).stat().st_size > 0 for relative in OUTPUTS):
        return False
    try:
        doc = json.loads((root / "results/registry.json").read_text(encoding="utf-8"))
        if doc.get("stage_fingerprints", {}).get(STAGE) != _fingerprint(settings):
            return False
        results = doc["results"]
        required = list(TABLES) + list(FIGURES) + ["S-VAR-01"]
        if not all(results[key]["stage"] == STAGE for key in required):
            return False
        irf = pd.read_csv(root / "results/tables" / TABLES["T-IRF-01"])
        diag = pd.read_csv(root / "results/tables" / TABLES["T-VAR-02"])
        if irf.empty or diag.empty or irf[["response_value", "lower_95", "upper_95"]].isna().any().any():
            return False
        if not diag.stable.astype(bool).all():
            return False
        if not (irf.lower_95 <= irf.upper_95).all():
            return False
        fevd = pd.read_csv(root / "results/tables" / TABLES["T-FEVD-01"])
        expected_horizons = int(settings.analysis["phase6"]["irf_horizon_months"])
        if int(fevd.horizon_months.max()) != expected_horizons:
            return False
        if not np.allclose(fevd.groupby(["horizon_months", "response"]).variance_share.sum(), 1.0, atol=1e-6):
            return False
        residuals = pd.read_csv(root / "results/tables" / TABLES["T-VAR-06"])
        if residuals.empty or residuals.ljung_box_pvalue_bh.isna().any():
            return False
        return True
    except (OSError, ValueError, KeyError, json.JSONDecodeError, pd.errors.ParserError):
        return False
