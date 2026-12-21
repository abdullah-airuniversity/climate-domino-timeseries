"""Phase 13 report audit stage: validate traceability and selected numeric claims."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pandas as pd

STAGE = "s12_build_report"
REPORT = "report/report.md"
BIB = "report/references.bib"
REGISTRY = "results/registry.json"
OUTPUT = "report/report_audit.json"
REQUIRED_BIB_KEYS = {
    "adnan2016pakistanprecip", "kazmi2023enso", "virk2026extremeprecip",
    "curtis2008enso", "iizumi2014cropyields", "ubilava2017wheat",
    "kotz2024inflation", "wmo2016drought", "bergmeir2018cv",
    "yasuda2018moonenso", "ray2007tidalconnection", "joshi2023lunarclimate",
    "stahle1998soi",
}
ID_PATTERN = re.compile(r"\b(?P<kind>[TFS])-(?P<group>[A-Z]+)-(?P<start>\d+)(?:[–-](?P<end>\d+))?\b")
BIB_PATTERN = re.compile(r"@\w+\{([^,\s]+),")


def _fingerprint(settings) -> str:
    h = hashlib.sha256()
    for rel in (REPORT, BIB, REGISTRY, "data/MANIFEST.md", "DECISIONS.md", "LITERATURE.md", "HYPOTHESES.md", "pipelines/s12_build_report.py"):
        path = settings.root / rel
        if not path.is_file():
            raise FileNotFoundError(f"Phase 13 audit input missing: {path}")
        h.update(rel.encode())
        h.update(path.read_bytes())
    return h.hexdigest()


def _expand_ids(text: str) -> list[str]:
    ids: set[str] = set()
    for match in ID_PATTERN.finditer(text):
        start = int(match.group("start"))
        end = int(match.group("end") or start)
        if end < start or end - start > 100:
            raise ValueError(f"Invalid result-ID range: {match.group(0)}")
        ids.update(f"{match.group('kind')}-{match.group('group')}-{n:02d}" for n in range(start, end + 1))
    return sorted(ids)


def _numeric_checks(root: Path) -> dict:
    slopes = pd.read_csv(root / "results/tables/pakistan_h1_seasonal_enso_slopes.csv")
    row = slopes.loc[(slopes.region == "Pakistan") & (slopes.season == "Rabi")].iloc[0]
    assert abs(float(row.effect_mm_per_roni_c) - 15.2810294) < 1e-5
    assert abs(float(row.pvalue_bh) - 0.0340983) < 1e-5

    global_rain = pd.read_csv(root / "results/tables/global_rainfall_phase_omnibus.csv")
    significant = global_rain.loc[global_rain.pvalue_bh < 0.05]
    assert set(zip(significant.region, significant.season)) == {
        ("Argentina_Pampas", "Summer"), ("Indonesia", "Wet"), ("Southern_Africa", "Summer")
    }

    lunar = pd.read_csv(root / "results/tables/lunar_surrogate_tests.csv")
    primary = lunar.loc[(lunar.source == "hadisst_based_nino34") & (lunar.test == "six_target_bins_minus_remaining_bins")].iloc[0]
    direction = lunar.loc[(lunar.source == "hadisst_based_nino34") & (lunar.test == "registered_direction_score")].iloc[0]
    assert abs(float(primary.observed_effect) - (-0.0139518372)) < 1e-8
    assert abs(float(primary.p_fdr_bh_all8) - 0.9072185563) < 1e-8
    assert abs(float(direction.p_fdr_bh_all8) - 0.0879824035) < 1e-8

    forecasts = pd.read_csv(root / "results/tables/T-FCST-03.csv")
    primary_fc = forecasts.loc[forecasts.comparison == "sarimax_climate_controls_vs_seasonal_naive"]
    secondary_fc = forecasts.loc[forecasts.comparison == "sarimax_climate_controls_vs_sarima"]
    climate_ablation = forecasts.loc[forecasts.comparison == "sarimax_climate_controls_vs_sarimax_controls"]
    assert len(primary_fc) == len(secondary_fc) == len(climate_ablation) == 4
    assert int((primary_fc.p_fdr_bh < 0.05).sum()) == 3
    assert int((secondary_fc.p_fdr_bh < 0.05).sum()) == 0
    assert abs(float(secondary_fc.p_fdr_bh.min()) - 0.3207455675) < 1e-8
    assert climate_ablation.n.eq(76).all()
    assert climate_ablation.ci95_low.lt(0).all() and climate_ablation.ci95_high.gt(0).all()
    assert int((climate_ablation.p_fdr_bh < 0.05).sum()) == 0
    assert abs(float(climate_ablation.p_fdr_bh.min()) - 0.2576558571) < 1e-8

    return {
        "pakistan_rabi_slope_mm_per_c": float(row.effect_mm_per_roni_c),
        "pakistan_rabi_slope_bh_q": float(row.pvalue_bh),
        "global_rainfall_fdr_significant_region_seasons": len(significant),
        "lunar_primary_effect_c": float(primary.observed_effect),
        "lunar_primary_bh_q": float(primary.p_fdr_bh_all8),
        "lunar_direction_bh_q": float(direction.p_fdr_bh_all8),
        "forecast_sarimax_vs_seasonal_naive_fdr_significant_horizons": int((primary_fc.p_fdr_bh < 0.05).sum()),
        "forecast_sarimax_vs_sarima_fdr_significant_horizons": int((secondary_fc.p_fdr_bh < 0.05).sum()),
        "forecast_climate_ablation_fdr_significant_horizons": int((climate_ablation.p_fdr_bh < 0.05).sum()),
        "forecast_climate_ablation_minimum_bh_q": float(climate_ablation.p_fdr_bh.min()),
    }


def build_audit(root: Path) -> dict:
    text = (root / REPORT).read_text(encoding="utf-8")
    registry = json.loads((root / REGISTRY).read_text(encoding="utf-8"))
    bib = (root / BIB).read_text(encoding="utf-8")
    cited_ids = _expand_ids(text)
    missing_ids = [rid for rid in cited_ids if rid not in registry.get("results", {})]
    if missing_ids:
        raise ValueError(f"Report cites unregistered result IDs: {missing_ids}")
    missing_payloads = []
    for rid in cited_ids:
        entry = registry["results"][rid]
        if entry.get("kind") in {"table", "figure"} and not (root / entry["payload"]).is_file():
            missing_payloads.append(rid)
    if missing_payloads:
        raise FileNotFoundError(f"Report references missing result payloads: {missing_payloads}")
    available_bib = set(BIB_PATTERN.findall(bib))
    missing_bib = sorted(REQUIRED_BIB_KEYS - available_bib)
    if missing_bib:
        raise ValueError(f"Required verified bibliography entries absent: {missing_bib}")
    for heading in ("Abstract", "Introduction", "Literature review", "Data", "Methods", "Results", "Discussion", "Limitations", "Conclusion", "References", "Appendix"):
        if heading.lower() not in text.lower():
            raise ValueError(f"Required report section missing: {heading}")
    numeric = _numeric_checks(root)
    return {
        "schema_version": 1,
        "report": REPORT,
        "cited_result_ids": cited_ids,
        "cited_result_id_count": len(cited_ids),
        "required_bibliography_keys_checked": sorted(REQUIRED_BIB_KEYS),
        "numeric_claims_cross_checked": numeric,
        "limitations": ["This automated audit validates registered result references and selected headline numbers; it does not prove every prose sentence is free of interpretation error."],
    }


def run(settings) -> None:
    root = settings.root
    audit = build_audit(root)
    audit["stage_fingerprint"] = _fingerprint(settings)
    (root / OUTPUT).write_text(json.dumps(audit, indent=2), encoding="utf-8")


def check(settings) -> bool:
    path = settings.root / OUTPUT
    if not path.is_file():
        return False
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        expected = build_audit(settings.root)
        return saved.get("stage_fingerprint") == _fingerprint(settings) and all(saved.get(k) == v for k, v in expected.items())
    except Exception:
        return False
