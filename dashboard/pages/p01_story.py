"""Page 1: Moon-to-kitchen narrative from registered report/story.md."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from dashboard.components.data_loader import ROOT, get_entry, load_registered_text, render_unavailable


def render(root: Path = ROOT) -> None:
    st.title("1. Story: Can the Moon Make Your Flour More Expensive?")
    st.caption(
        "Read-only synthesis from registered artifact `S-STORY-01` (`report/story.md`). "
        "All claims are observational associations or predictive comparisons, not causal effects."
    )

    story_md = load_registered_text("S-STORY-01", root)
    if story_md is None:
        render_unavailable(
            "Story synthesis (`S-STORY-01`)",
            "Registered narrative `report/story.md` is missing from `results/registry.json` or disk.",
        )
        return

    entry = get_entry("S-STORY-01", root) or {}
    cited_count = entry.get("params", {}).get("cited_result_ids_count", "—")
    st.info(f"Traceability check: `S-STORY-01` cites **{cited_count}** registered result IDs (`T-*`, `F-*`, `S-*`).")
    st.markdown(story_md)


if __name__ == "__main__":
    render()
