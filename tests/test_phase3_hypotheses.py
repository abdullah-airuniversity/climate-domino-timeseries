from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

def test_all_hypotheses_are_registered_with_protocol_fields() -> None:
    text = (ROOT / "HYPOTHESES.md").read_text(encoding="utf-8")
    for number in range(1, 12):
        section_match = re.search(rf"(?ms)^### H{number} — .*?(?=^### H(?:\d+) — |^## Deviations and amendments)", text)
        assert section_match, f"H{number} is missing or not separately registered"
        section = section_match.group(0)
        assert "- **Question:**" in section
        assert "- **Expected sign:**" in section
        assert "- **Multiplicity:**" in section
        assert "- **Primary test:**" in section or "- **Primary metric / test:**" in section
    assert "BH-FDR `q=0.05`" in text
    assert "No Granger test on the deterministic lunar phase" in text
