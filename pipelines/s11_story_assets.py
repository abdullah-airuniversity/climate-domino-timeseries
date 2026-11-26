"""Phase 11: story synthesis traceability audit and registry registration."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from climate_domino.reporting.registry import register_result

STAGE = "s11_story_assets"
STORY_ID = "S-STORY-01"
INPUTS = (
    "report/story.md",
    "report/references.bib",
    "HYPOTHESES.md",
    "DECISIONS.md",
    "pipelines/s11_story_assets.py",
)
OUTPUTS = ("report/story.md", "results/registry.json")

RESULT_ID_RE = re.compile(r"\b(?:T|F|S)-(?:EDA|ST|LAG|GR|VAR|IRF|FEVD|PAK|GLB|FCST|LUN)-\d+\b")
BIB_KEY_RE = re.compile(r"@\w+\{([^,\s]+),")


def _fingerprint(settings) -> str:
    h = hashlib.sha256()
    for rel in INPUTS:
        p = settings.root / rel
        if not p.is_file():
            raise FileNotFoundError(f"Phase 11 input missing: {p}")
        h.update(p.read_bytes())
    return h.hexdigest()


def _audit_story(root: Path, reg: dict) -> tuple[list[str], list[str]]:
    story_text = (root / "report/story.md").read_text(encoding="utf-8")
    bib_text = (root / "report/references.bib").read_text(encoding="utf-8")
    bib_keys = set(BIB_KEY_RE.findall(bib_text))
    results = reg.get("results", {})

    cited_ids = sorted(set(RESULT_ID_RE.findall(story_text)))
    if not cited_ids:
        raise ValueError("report/story.md cites no registered result IDs.")
    missing_ids = [rid for rid in cited_ids if rid not in results]
    if missing_ids:
        raise ValueError(f"report/story.md cites unregistered result IDs: {missing_ids}")

    # Verify every cited result's file payload exists if it is a file path
    for rid in cited_ids:
        entry = results[rid]
        if entry.get("kind") in {"table", "figure"}:
            payload = root / entry["payload"]
            if not payload.is_file():
                raise FileNotFoundError(f"Registered payload missing for {rid}: {payload}")

    # Verify all H1..H11 are explicitly covered
    for h_num in range(1, 12):
        if f"H{h_num} " not in story_text and f"H{h_num}—" not in story_text:
            raise ValueError(f"Hypothesis H{h_num} missing from report/story.md")

    # Verify any bib keys referenced in backticks exist in references.bib
    cited_bib = [tok for tok in re.findall(r"`([a-z0-9_]+)`", story_text) if tok in bib_keys]
    if not cited_bib:
        raise ValueError("report/story.md cites no verified bibliography keys from report/references.bib")

    return cited_ids, sorted(set(cited_bib))


def run(settings) -> None:
    root = settings.root
    regpath = root / "results/registry.json"
    if not regpath.is_file():
        raise FileNotFoundError(f"Registry missing: {regpath}")
    reg = json.loads(regpath.read_text(encoding="utf-8"))
    reg.setdefault("results", {})
    reg.setdefault("stage_fingerprints", {})

    cited_ids, cited_bib = _audit_story(root, reg)
    reg["results"].pop(STORY_ID, None)
    reg["results"][STORY_ID] = register_result(
        STORY_ID,
        "scalar",
        Path("report/story.md"),
        STAGE,
        {
            "description": "Traceable Phase 11 narrative synthesis, chain scorecard, H1-H11 summary, case studies, and verdict.",
            "cited_result_ids_count": len(cited_ids),
            "cited_bib_keys": cited_bib,
        },
        None,
        ("1706", "2026-10"),
    )
    reg["stage_fingerprints"][STAGE] = _fingerprint(settings)
    regpath.write_text(json.dumps(reg, indent=2), encoding="utf-8")


def check(settings) -> bool:
    root = settings.root
    regpath = root / "results/registry.json"
    if not regpath.is_file() or not (root / "report/story.md").is_file():
        return False
    reg = json.loads(regpath.read_text(encoding="utf-8"))
    if reg.get("stage_fingerprints", {}).get(STAGE) != _fingerprint(settings):
        return False
    if STORY_ID not in reg.get("results", {}):
        return False
    try:
        _audit_story(root, reg)
    except Exception:
        return False
    return True
