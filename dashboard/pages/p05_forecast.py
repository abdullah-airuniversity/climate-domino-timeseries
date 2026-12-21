"""Page 5: Leakage-safe expanding-window forecasts with baseline comparisons."""
from __future__ import annotations

from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from dashboard.components.theme import TOKENS, apply_plotly_theme, render_kpi_row, render_page_header

from dashboard.components.data_loader import ROOT, load_registered_table, render_unavailable

MODEL_LABELS = {
    "naive": "Last-value naive (baseline)",
    "seasonal_naive": "Seasonal naive (primary baseline)",
    "sarima": "Univariate SARIMA",
    "sarimax_controls": "SARIMAX (controls only)",
    "sarimax_climate_controls": "SARIMAX (climate + controls)",
}
MODEL_COLORS = {
    "naive": TOKENS["text_muted"],
    "seasonal_naive": TOKENS["amber"],
    "sarima": TOKENS["blue"],
    "sarimax_controls": TOKENS["pink"],
    "sarimax_climate_controls": TOKENS["green"],
}


def render(root: Path = ROOT) -> None:
    render_page_header("FORECASTS · ROLLING ORIGIN", "Food CPI YoY (%)", "Compare time-ordered food-inflation forecasts. Naive and seasonal-naive baselines remain visible at every horizon.")

    fcst = load_registered_table("T-FCST-01", root)
    metrics = load_registered_table("T-FCST-02", root)
    dm = load_registered_table("T-FCST-03", root)
    regime = load_registered_table("T-FCST-05", root)

    if fcst is None or metrics is None:
        render_unavailable("Forecast tables (`T-FCST-01` / `T-FCST-02`)", "Registered Phase 9 forecast outputs are missing.")
        return

    col1, col2 = st.columns(2)
    with col1:
        horizon = st.selectbox("Forecast horizon (months ahead)", options=sorted(fcst["horizon"].unique()), index=0)
    with col2:
        extra_models = st.multiselect(
            "Additional models (baselines always shown)",
            options=["sarima", "sarimax_controls", "sarimax_climate_controls"],
            default=["sarima", "sarimax_climate_controls"],
            format_func=lambda m: MODEL_LABELS.get(m, m),
        )

    # Always include both baselines per requirements
    shown_models = ["naive", "seasonal_naive"] + [m for m in extra_models if m not in ("naive", "seasonal_naive")]
    sub = fcst[(fcst["horizon"] == horizon) & (fcst["model"].isin(shown_models))].copy()
    sub["target_date"] = sub["target_date"].astype(str)
    sub = sub.sort_values("target_date")

    h_metrics = metrics[metrics["horizon"] == horizon]
    if not h_metrics.empty and {"model", "rmse"}.issubset(h_metrics.columns):
        best_row = h_metrics.loc[h_metrics["rmse"].idxmin()]
        s_naive = h_metrics.loc[h_metrics["model"] == "seasonal_naive"]
        s_naive_rmse = f"{float(s_naive['rmse'].iloc[0]):.2f} pp" if not s_naive.empty else "—"
        clim_row = h_metrics.loc[h_metrics["model"] == "sarimax_climate_controls"]
        clim_rmse = f"{float(clim_row['rmse'].iloc[0]):.2f} pp" if not clim_row.empty else "—"
        render_kpi_row(
            [
                {"label": f"Best RMSE (h = {horizon})", "value": f"{float(best_row['rmse']):.2f} pp", "delta": MODEL_LABELS.get(str(best_row["model"]), str(best_row["model"])), "tone": "positive"},
                {"label": "Seasonal Naive RMSE", "value": s_naive_rmse, "delta": "Primary baseline"},
                {"label": "Climate + Controls RMSE", "value": clim_rmse, "delta": "SARIMAX"},
                {"label": "Target Observations", "value": f"{sub['target_date'].nunique():,}", "delta": "Rolling-origin windows"},
            ]
        )

    fig = go.Figure()
    actual_df = sub.drop_duplicates("target_date")
    fig.add_trace(
        go.Scatter(
            x=actual_df["target_date"],
            y=actual_df["actual"],
            mode="lines+markers",
            name="Actual Food CPI YoY (%)",
            line=dict(color=TOKENS["charcoal"], width=2.4),
            marker=dict(size=4, color=TOKENS["charcoal"]),
        )
    )

    show_intervals = st.checkbox("Show 95% prediction intervals for SARIMA / SARIMAX", value=True)
    for m in shown_models:
        mdf = sub[sub["model"] == m]
        if mdf.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=mdf["target_date"],
                y=mdf["prediction"],
                mode="lines",
                name=MODEL_LABELS.get(m, m),
                line=dict(color=MODEL_COLORS.get(m, TOKENS["charcoal"]), dash="dot" if "naive" in m else "solid", width=1.9),
            )
        )
        if show_intervals and m in ("sarima", "sarimax_controls", "sarimax_climate_controls"):
            fig.add_trace(
                go.Scatter(
                    x=list(mdf["target_date"]) + list(mdf["target_date"][::-1]),
                    y=list(mdf["upper"]) + list(mdf["lower"][::-1]),
                    fill="toself",
                    fillcolor={
                        "sarima": "rgba(84, 124, 203, 0.10)",
                        "sarimax_controls": "rgba(216, 91, 131, 0.10)",
                        "sarimax_climate_controls": "rgba(32, 191, 104, 0.10)",
                    }[m],
                    line=dict(color="rgba(255,255,255,0)"),
                    name=f"{MODEL_LABELS[m]} 95% interval",
                    hoverinfo="skip",
                )
            )

    fig.update_layout(
        title=f"Rolling-Origin Food CPI YoY Forecasts at Horizon h = {horizon} Month(s)",
        xaxis_title="Target date",
        yaxis_title="Food CPI YoY (%)",
        hovermode="x unified",
        height=470,
        margin=dict(t=55, b=95),
        legend=dict(orientation="h", yanchor="top", y=-0.18, xanchor="left", x=0),
    )
    apply_plotly_theme(fig)
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader(f"Accuracy Metrics at h = {horizon} (`T-FCST-02`)")
        st.dataframe(metrics[metrics["horizon"] == horizon].reset_index(drop=True), use_container_width=True)
    with c2:
        st.subheader("Diebold–Mariano Tests (`T-FCST-03`)")
        if dm is not None:
            st.dataframe(dm[dm["horizon"] == horizon].reset_index(drop=True), use_container_width=True)
        else:
            render_unavailable("DM test table (`T-FCST-03`)", "Missing DM test output.")

    if regime is not None:
        with st.expander("Normal vs Shock Regime Breakdown (`T-FCST-05`)"):
            st.dataframe(regime[regime["horizon"] == horizon].reset_index(drop=True), use_container_width=True)


if __name__ == "__main__":
    render()
