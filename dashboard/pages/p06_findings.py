"""Page 6: Chain Scorecard, H1-H11 findings, and limitations."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from dashboard.components.data_loader import ROOT, load_registered_table, load_registered_text, render_unavailable


def _extract_section(md_text: str, heading: str, next_heading: str | None) -> str:
    start = md_text.find(heading)
    if start == -1:
        return ""
    if next_heading:
        end = md_text.find(next_heading, start)
        if end != -1:
            return md_text[start:end].strip()
    return md_text[start:].strip()


def render(root: Path = ROOT) -> None:
    st.title("6. Findings: Chain Scorecard, Hypotheses H1–H11, and Limitations")
    st.caption("All findings are pulled directly from registered artifact `S-STORY-01` and registered Phase 5–10 tables.")

    story_md = load_registered_text("S-STORY-01", root)
    if story_md is None:
        render_unavailable("Findings synthesis (`S-STORY-01`)", "Registered `report/story.md` is missing.")
        return

    tab_score, tab_hyp, tab_lim, tab_tables = st.tabs(["Chain Scorecard", "Hypotheses H1–H11", "Honest Verdict & Limitations", "Key Registered Tables"])

    with tab_score:
        sec = _extract_section(story_md, "## 2. Chain Scorecard", "## 3. Pre-Registered Hypotheses")
        st.markdown(sec or "Scorecard section not found.")

    with tab_hyp:
        sec = _extract_section(story_md, "## 3. Pre-Registered Hypotheses", "## 4. Case-Study Timelines")
        st.markdown(sec or "Hypotheses section not found.")

    with tab_lim:
        sec = _extract_section(story_md, "## 5. Honest Verdict", None)
        st.markdown(sec or "Verdict section not found.")

    with tab_tables:
        table_choice = st.selectbox(
            "Inspect underlying registered table",
            options=[
                ("T-PAK-02", "Pakistan H1 seasonal ENSO–rainfall slopes"),
                ("T-PAK-08", "Pakistan H4 ENSO early-warning metrics"),
                ("T-LAG-03", "Phase 5 prewhitened cross-correlation peaks"),
                ("T-GR-01", "Phase 5 Granger predictive-precedence tests"),
                ("T-LUN-03", "Phase 10 lunar surrogate & BH-FDR tests"),
            ],
            format_func=lambda item: f"{item[0]} — {item[1]}",
        )
        df = load_registered_table(table_choice[0], root)
        if df is not None:
            st.dataframe(df, use_container_width=True)
        else:
            render_unavailable(table_choice[0], "Selected table file is missing.")


if __name__ == "__main__":
    render()
