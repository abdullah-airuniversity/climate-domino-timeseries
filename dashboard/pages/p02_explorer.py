"""Page 2: Interactive time-series explorer with ENSO shading and flood/drought markers."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard.components.data_loader import ROOT, load_monthly_master, render_unavailable

EXPLORER_VARS = {
    "RONI (°C anomaly)": "roni",
    "Niño 3.4 (°C anomaly)": "nino34",
    "Pakistan Rainfall (mm/month)": "rainfall_mm",
    "Pakistan Rainfall Anomaly (mm)": "rain_anom_mm",
    "Pakistan SPI-3 (SD)": "spi_3",
    "Pakistan Food CPI YoY (%)": "food_cpi_yoy_pct",
    "PKR/USD Exchange Rate YoY (%)": "pkr_per_usd_yoy_pct",
    "SBP Policy Rate (%)": "policy_rate_pct",
    "World Wheat YoY (%)": "wheat_yoy_pct",
    "World Rice YoY (%)": "rice_yoy_pct",
    "Brent Crude Oil YoY (%)": "brent_oil_yoy_pct",
}


def _phase_spans(df: pd.DataFrame) -> list[tuple[pd.Timestamp, pd.Timestamp, str]]:
    spans: list[tuple[pd.Timestamp, pd.Timestamp, str]] = []
    if "enso_phase" not in df.columns or df.empty:
        return spans
    cur_phase = None
    start_dt = None
    prev_dt = None
    for dt, phase in zip(df["date"], df["enso_phase"]):
        if phase != cur_phase:
            if cur_phase in ("El_Nino", "La_Nina") and start_dt is not None and prev_dt is not None:
                spans.append((start_dt, prev_dt + pd.Timedelta(days=28), cur_phase))
            cur_phase = phase
            start_dt = dt
        prev_dt = dt
    if cur_phase in ("El_Nino", "La_Nina") and start_dt is not None and prev_dt is not None:
        spans.append((start_dt, prev_dt + pd.Timedelta(days=28), cur_phase))
    return spans


def render(root: Path = ROOT) -> None:
    st.title("2. Data Explorer: Climate, Commodities, and Inflation")
    st.caption(
        "Interactive view of `data/processed/monthly_master.parquet`. "
        "Shading marks NOAA CPC El Niño / La Niña episodes; markers show configured flood months and SPI-3 drought months."
    )

    df = load_monthly_master(root)
    if df is None or df.empty:
        render_unavailable("Monthly master dataset", "`data/processed/monthly_master.parquet` is missing or empty.")
        return

    available = {label: col for label, col in EXPLORER_VARS.items() if col in df.columns}
    if not available:
        render_unavailable("Explorer variables", "No configured explorer columns found in `monthly_master.parquet`.")
        return

    col1, col2 = st.columns([2, 1])
    with col1:
        selected_labels = st.multiselect(
            "Select variables to plot",
            options=list(available.keys()),
            default=[k for k in ("Pakistan Food CPI YoY (%)", "Pakistan SPI-3 (SD)", "RONI (°C anomaly)") if k in available],
        )
    with col2:
        show_enso = st.checkbox("Show ENSO phase shading", value=True)
        show_floods = st.checkbox("Show flood event markers", value=True)
        show_droughts = st.checkbox("Show SPI-3 ≤ -1.0 drought markers", value=True)

    min_yr, max_yr = int(df["date"].dt.year.min()), int(df["date"].dt.year.max())
    yr_range = st.slider("Year range", min_value=min_yr, max_value=max_yr, value=(max(min_yr, 2008), max_yr))
    sub = df[(df["date"].dt.year >= yr_range[0]) & (df["date"].dt.year <= yr_range[1])].copy()

    if not selected_labels:
        st.info("Select at least one variable above to render the chart.")
        return

    fig = go.Figure()
    for label in selected_labels:
        col_name = available[label]
        fig.add_trace(go.Scatter(x=sub["date"], y=sub[col_name], mode="lines", name=label))

    if show_enso:
        for s_dt, e_dt, phase in _phase_spans(sub):
            color = "rgba(201, 76, 76, 0.14)" if phase == "El_Nino" else "rgba(68, 119, 170, 0.14)"
            fig.add_vrect(x0=s_dt, x1=e_dt, fillcolor=color, layer="below", line_width=0)

    if show_floods and "flood_dummy" in sub.columns:
        flood_dates = sub.loc[sub["flood_dummy"] == 1.0, "date"]
        for dt in flood_dates:
            fig.add_vline(x=dt, line_dash="dot", line_color="#2c3e50", line_width=1.4)
            fig.add_annotation(x=dt, y=1.0, yref="paper", text=f"Flood {dt.strftime('%Y-%m')}", showarrow=False, yanchor="bottom", font=dict(size=10))

    if show_droughts and "spi_3" in sub.columns:
        drought_sub = sub[sub["spi_3"] <= -1.0]
        if not drought_sub.empty:
            fig.add_trace(
                go.Scatter(
                    x=drought_sub["date"],
                    y=drought_sub["spi_3"],
                    mode="markers",
                    name="Drought month (SPI-3 ≤ -1.0)",
                    marker=dict(color="#d35400", size=6, symbol="triangle-down"),
                )
            )

    fig.update_layout(
        height=480,
        hovermode="x unified",
        xaxis_title="Month",
        yaxis_title="Selected unit (see legend)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(t=60, b=40),
    )
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Sources: NOAA CPC RONI, DWD GPCC v2025 (through 2026-08), World Bank / PBS Food CPI (transition at 2025-04), SBP, World Bank Pink Sheet.")


if __name__ == "__main__":
    render()
