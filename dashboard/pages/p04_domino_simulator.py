"""Page 4: Domino Simulator — model-based VAR impulse responses with uncertainty bands."""
from __future__ import annotations

from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from dashboard.components.theme import TOKENS, apply_plotly_theme, render_page_header

from dashboard.components.data_loader import ROOT, load_registered_table, render_unavailable

IMPULSE_LABELS = {
    "roni": "ENSO (RONI, +1 SD shock scaled)",
    "rain_anom_mm": "Pakistan Rainfall Anomaly (+1 SD shock scaled)",
    "pkr_per_usd_yoy_pct": "PKR/USD YoY Depreciation (+1 SD shock scaled)",
    "brent_oil_yoy_pct": "Brent Oil YoY (+1 SD shock scaled)",
}
RESPONSE_LABELS = {
    "rain_anom_mm": "Pakistan Rainfall Anomaly (Δmm/month)",
    "food_cpi_yoy_pct": "Pakistan Food CPI YoY (Δpp)",
    "headline_cpi_yoy_pct": "Pakistan Headline CPI YoY (Δpp)",
    "policy_rate_pct": "SBP Policy Rate (Δpp)",
}


def render(root: Path = ROOT) -> None:
    render_page_header("SHOCK SIMULATOR · MODEL-BASED", "Impulse response explorer", "Explore how registered VAR impulse responses scale under alternative shock sizes. This is a model illustration, not a prediction.")
    st.warning(
        "**Model-based impulse response, not a prediction.** "
        "Curves scale the registered 7-variable Pakistan VAR(6) impulse responses (`T-IRF-01` / `T-IRF-02`, 2015-06–2026-08) "
        "with 95% circular 12-month moving-block bootstrap bands. Multivariate residual whiteness and normality tests reject (`T-VAR-02`), "
        "and most bootstrap bands include zero."
    )

    method_choice = st.radio(
        "IRF identification",
        options=["Orthogonalized Cholesky (`T-IRF-01`)", "Generalized Pesaran–Shin (`T-IRF-02`)"],
        horizontal=True,
    )
    rid = "T-IRF-01" if "T-IRF-01" in method_choice else "T-IRF-02"
    irf_df = load_registered_table(rid, root)
    diag_df = load_registered_table("T-VAR-02", root)

    if irf_df is None or irf_df.empty:
        render_unavailable(f"VAR IRF table (`{rid}`)", "Registered Phase 6 IRF table is missing.")
        return

    impulses = [k for k in IMPULSE_LABELS if k in irf_df["impulse"].unique()]
    responses = [k for k in RESPONSE_LABELS if k in irf_df["response"].unique()]
    if not impulses or not responses:
        render_unavailable("IRF variables", "Expected impulse/response variables not found in registered IRF table.")
        return

    col1, col2 = st.columns([2, 1])
    with col1:
        impulse = st.selectbox("Select shock variable (impulse)", options=impulses, format_func=lambda x: IMPULSE_LABELS[x])
    with col2:
        shock_scale = st.slider("Shock multiplier (× 1 SD)", min_value=-2.0, max_value=2.0, value=1.0, step=0.25)

    cols = st.columns(2)
    for idx, resp in enumerate(responses):
        sub = irf_df[(irf_df["impulse"] == impulse) & (irf_df["response"] == resp)].sort_values("horizon_months")
        if sub.empty:
            continue
        y = sub["response_value"] * shock_scale
        lo = (sub["lower_95"] * shock_scale) if shock_scale >= 0 else (sub["upper_95"] * shock_scale)
        hi = (sub["upper_95"] * shock_scale) if shock_scale >= 0 else (sub["lower_95"] * shock_scale)

        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=list(sub["horizon_months"]) + list(sub["horizon_months"][::-1]),
                y=list(hi) + list(lo[::-1]),
                fill="toself",
                fillcolor="rgba(32, 191, 104, 0.12)",
                line=dict(color="rgba(255,255,255,0)"),
                name="95% bootstrap band",
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=sub["horizon_months"],
                y=y,
                mode="lines+markers",
                name="Point IRF",
                line=dict(color=TOKENS["green"], width=2.2),
                marker=dict(size=4.5, color=TOKENS["green"]),
            )
        )
        fig.add_hline(y=0, line_dash="dash", line_color=TOKENS["text_muted"], line_width=1)
        fig.update_layout(
            title=RESPONSE_LABELS[resp],
            xaxis_title="Horizon (months)",
            yaxis_title="Response",
            height=300,
            margin=dict(t=45, b=35, l=45, r=20),
            showlegend=(idx == 0),
        )
        apply_plotly_theme(fig)
        cols[idx % 2].plotly_chart(fig, use_container_width=True)

    if diag_df is not None and not diag_df.empty:
        with st.expander("VAR Residual Diagnostics (`T-VAR-02`)"):
            st.dataframe(diag_df, use_container_width=True)


if __name__ == "__main__":
    render()
