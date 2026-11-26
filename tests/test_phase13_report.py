from pathlib import Path

from pipelines.s12_build_report import _expand_ids, build_audit

ROOT = Path(__file__).resolve().parents[1]

def test_report_cited_id_ranges_expand_and_resolve() -> None:
    ids = _expand_ids("(T-PAK-02–08; F-LUN-01–02; S-STORY-01)")
    assert len(ids) == 10
    audit = build_audit(ROOT)
    assert audit["cited_result_id_count"] >= 30

def test_report_numeric_headline_claims_match_registered_tables() -> None:
    metrics = build_audit(ROOT)["numeric_claims_cross_checked"]
    assert metrics["pakistan_rabi_slope_bh_q"] < 0.05
    assert metrics["lunar_primary_bh_q"] > 0.05
    assert metrics["forecast_sarimax_vs_sarima_fdr_significant_horizons"] == 0
