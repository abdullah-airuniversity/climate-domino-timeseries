import json
import re
from pathlib import Path

from climate_domino.config import load_settings
from pipelines.s11_story_assets import BIB_KEY_RE, RESULT_ID_RE, STORY_ID, check as story_check

ROOT = Path(__file__).resolve().parents[1]


def test_phase11_story_contract_and_traceability() -> None:
    settings = load_settings(ROOT)
    assert story_check(settings)

    story_text = (ROOT / "report" / "story.md").read_text(encoding="utf-8")
    reg = json.loads((ROOT / "results" / "registry.json").read_text(encoding="utf-8"))
    results = reg["results"]
    assert STORY_ID in results

    cited_ids = set(RESULT_ID_RE.findall(story_text))
    assert len(cited_ids) >= 20
    for rid in cited_ids:
        assert rid in results, f"Unregistered result ID cited in story.md: {rid}"
        if results[rid]["kind"] in {"table", "figure"}:
            assert (ROOT / results[rid]["payload"]).is_file()

    bib_keys = set(BIB_KEY_RE.findall((ROOT / "report" / "references.bib").read_text(encoding="utf-8")))
    cited_bib = {tok for tok in re.findall(r"`([a-z0-9_]+)`", story_text) if tok in bib_keys}
    assert len(cited_bib) >= 5

    for h in range(1, 12):
        assert f"H{h}" in story_text
    for marker in ("Chain Scorecard", "Honest Verdict", "Unavailable", "Found", "Not found", "Inconclusive"):
        assert marker in story_text
    assert len(re.findall(r"^### Case \d+:", story_text, flags=re.MULTILINE)) >= 3
