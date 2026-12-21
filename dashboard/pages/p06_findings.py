"""Page 6: Chain Scorecard, H1-H11 findings, and limitations."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard.components.data_loader import ROOT, load_registered_table, load_registered_text, render_unavailable
from dashboard.components.theme import render_kpi_row, render_page_header, render_section_header

SCORECARD_ROWS = [
    {
        "Link": "1. Lunar Cycle → ENSO",
        "Status": "Not supported",
        "Key Result": "6-bin contrast: -0.014 °C (BH q = 0.907)",
        "Caveat": "Fewer than 8 effective cycles (1871–2015); no lunar ENSO forecast",
    },
    {
        "Link": "2. ENSO → Global Rainfall",
        "Status": "Exploratory",
        "Key Result": "3 / 10 omnibus tests BH-sig.; 0 / 20 pairwise",
        "Caveat": "Approximate regional boxes, not crop-area weighted",
    },
    {
        "Link": "3. ENSO → Pakistan Rainfall",
        "Status": "Season-specific",
        "Key Result": "Rabi: +15.28 mm/°C (q = 0.034); Kharif: 0 / 8",
        "Caveat": "Association only; monthly prewhitened link non-significant",
    },
    {
        "Link": "4. ENSO → Drought / Wet Episodes",
        "Status": "Not supported",
        "Key Result": "0 / 8 risk differences BH-sig. (min q = 0.461)",
        "Caveat": "El Niño 6m drought sensitivity 23.1%; false-alarm 53.3%",
    },
    {
        "Link": "5. Climate → Pakistan Crops",
        "Status": "No robust link",
        "Key Result": "0 / 18 rank tests BH-sig. (1981–2024)",
        "Caveat": "Low power (n = 4 drought yrs, n = 2 flood yrs)",
    },
    {
        "Link": "6. ENSO → World Crops & Prices",
        "Status": "Not supported",
        "Key Result": "0 / 18 world crops; 0 / 65 commodity lags",
        "Caveat": "Global aggregation may mask local responses",
    },
    {
        "Link": "7. Item-Level Price Pass-Through",
        "Status": "Unavailable",
        "Key Result": "Omitted (7 PBS annexures missing)",
        "Caveat": "Missing 2022-07–2022-12 and 2024-02 PDFs",
    },
    {
        "Link": "8. Rainfall / Global → Food CPI",
        "Status": "Bivariate only",
        "Key Result": "SPI-3 lag 10 r = -0.267 (q = 0.004)",
        "Caveat": "Granger fails FDR; SARIMAX does not beat SARIMA",
    },
    {
        "Link": "9. Food CPI → SBP Policy Rate",
        "Status": "Weak / Inconclusive",
        "Key Result": "Lag 2 r = 0.264 (q = 0.0498); 2.4% VAR FEVD",
        "Caveat": "Short sample (11 yrs); VAR diagnostics fail",
    },
]

HYPOTHESES_ROWS = [
    {"ID": "H1", "Hypothesis": "Pakistan seasonal dependence", "Outcome": "Found (Rabi)", "Summary": "Positive RONI–Rabi slope (+15.28 mm/°C, q = 0.034); 0/8 in Kharif"},
    {"ID": "H2", "Hypothesis": "El Niño / La Niña asymmetry", "Outcome": "Not found", "Summary": "0/16 mirror-symmetry contrasts survive BH-FDR (min q = 0.984)"},
    {"ID": "H3", "Hypothesis": "Regional heterogeneity", "Outcome": "Found (Rabi)", "Summary": "Equal-slope test rejected in Rabi (q = 0.0097); not in Kharif"},
    {"ID": "H4", "Hypothesis": "ENSO early-warning skill", "Outcome": "Not found", "Summary": "0/8 phase risk differences pass FDR; false alarms up to 53.3%"},
    {"ID": "H5", "Hypothesis": "Item-level pass-through timing", "Outcome": "Not testable", "Summary": "7 missing PBS annexures blocked item tests; aggregate SPI-3 lag 10 r = -0.267"},
    {"ID": "H6", "Hypothesis": "Global prices vs. local climate", "Outcome": "Inconclusive", "Summary": "Wheat/rice show bivariate links; Brent oil (10.6%) > rainfall (5.3%) in FEVD"},
    {"ID": "H7", "Hypothesis": "Food CPI → SBP policy rate", "Outcome": "Inconclusive", "Summary": "Lag 2 r = 0.264 (q = 0.0498), but Granger fails FDR and FEVD is 2.4%"},
    {"ID": "H8", "Hypothesis": "Incremental climate forecast value", "Outcome": "Not found vs. SARIMA", "Summary": "Beats seasonal naive (h=1,3,6), but 0/4 horizons beat SARIMA (q ≥ 0.321)"},
    {"ID": "H9", "Hypothesis": "Signal attenuation along chain", "Outcome": "Inconclusive", "Summary": "Mixed frequencies prevent direct monotonic comparison"},
    {"ID": "H10", "Hypothesis": "Structural breaks (2008 / 2022)", "Outcome": "Not testable", "Summary": "Insufficient pre/post observations (< 60 months rule); 2022–23 described"},
    {"ID": "H11", "Hypothesis": "18.6-yr lunar nodal cycle", "Outcome": "Not found", "Summary": "Primary HadISST 6-bin contrast null (q = 0.907); directional q = 0.088"},
]


def render(root: Path = ROOT) -> None:
    render_page_header(
        "FINDINGS · EVIDENCE SCORECARD",
        "Findings & Chain Scorecard",
        "Concise summary of registered evidence, pre-registered hypotheses (H1–H11), and key limitations.",
    )

    story_md = load_registered_text("S-STORY-01", root)
    if story_md is None:
        render_unavailable("Findings synthesis (`S-STORY-01`)", "Registered `report/story.md` is missing.")
        return

    render_kpi_row(
        [
            {"label": "Chain Links Tested", "value": "9", "delta": "Moon → Kitchen → SBP"},
            {"label": "Season-Specific Signals", "value": "2", "delta": "Rabi rainfall & bivariate CPI lags", "tone": "positive"},
            {"label": "Null / Not Supported", "value": "4", "delta": "Lunar, warnings, world crops, DM vs SARIMA"},
            {"label": "Inconclusive / Missing", "value": "3", "delta": "Annual crops, item PBS, policy rate"},
        ]
    )

    tab_score, tab_hyp, tab_lim, tab_tables = st.tabs(
        ["Chain Scorecard", "Hypotheses (H1–H11)", "Verdict & Limitations", "Registered Tables"]
    )

    with tab_score:
        render_section_header("Link-by-Link Evidence", "All metrics pulled directly from registered Phase 5–10 outputs.")
        st.dataframe(pd.DataFrame(SCORECARD_ROWS), use_container_width=True, hide_index=True)

    with tab_hyp:
        f_col, _ = st.columns([1, 2])
        with f_col:
            outcome_filter = st.selectbox(
                "Filter by outcome",
                options=["All", "Found (Rabi)", "Not found", "Not found vs. SARIMA", "Inconclusive", "Not testable"],
            )
        hyp_df = pd.DataFrame(HYPOTHESES_ROWS)
        if outcome_filter != "All":
            hyp_df = hyp_df[hyp_df["Outcome"] == outcome_filter]
        st.dataframe(hyp_df, use_container_width=True, hide_index=True)

    with tab_lim:
        c_left, c_right = st.columns(2, gap="large")
        with c_left:
            render_section_header("Short Verdict", "What the data actually supports")
            st.markdown(
                """
- **No unbroken domino chain:** Evidence does not establish a causal chain from lunar phase to Pakistan food inflation.
- **Clearer signal — Rabi rainfall:** Warmer preceding-season RONI is associated with wetter **Rabi** seasons nationally (`+15.28 mm/°C`, `q = 0.034`), especially in northern areas.
- **Weak operational value:** ENSO episode warnings have high false-alarm rates (up to `53.3%`), and climate predictors do not significantly beat univariate SARIMA in out-of-sample food CPI forecasts.
- **Macro co-shocks matter:** The 2022–23 food inflation surge (`48.65%` peak) coincided with `56.0%` PKR/USD depreciation alongside the 2022 floods.
                """
            )
        with c_right:
            render_section_header("Key Limitations", "Gaps and sample constraints")
            st.markdown(
                """
- **Missing PBS annexures:** `7` missing monthly item-price PDFs (`2022-07`–`2022-12`, `2024-02`) blocked perishable-vs-staple pass-through testing (`H5`).
- **Short CPI window:** Monthly food CPI starts `2008-07`, excluding the `1998–2002` multi-year drought.
- **Coarse spatial grid:** `0.5°` GPCC rainfall is coarser than `0.05°` CHIRPS, and global boxes are not crop-weighted.
- **Model diagnostics:** The 7-variable VAR fails residual whiteness and normality (`T-VAR-02`); `2016–2026` covers only `0.59` lunar cycles.
                """
            )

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
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            render_unavailable(table_choice[0], "Selected table file is missing.")


if __name__ == "__main__":
    render()
