"""Interactive, unit-aware monthly climate and food-price explorer."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from dashboard.components.data_loader import ROOT, load_monthly_master, render_unavailable
from dashboard.components.theme import (
    TOKENS,
    apply_plotly_theme,
    render_kpi_row,
    render_page_header,
)

EXPLORER_VARS = {
    "RONI · °C anomaly": "roni",
    "Niño 3.4 · °C anomaly": "nino34",
    "Rainfall · mm/month": "rainfall_mm",
    "Rainfall anomaly · mm": "rain_anom_mm",
    "Pakistan SPI-3 · SD": "spi_3",
    "Food CPI · % YoY": "food_cpi_yoy_pct",
    "PKR/USD · % YoY": "pkr_per_usd_yoy_pct",
    "SBP policy rate · %": "policy_rate_pct",
    "World wheat · % YoY": "wheat_yoy_pct",
    "World rice · % YoY": "rice_yoy_pct",
    "Brent crude · % YoY": "brent_oil_yoy_pct",
}


def _phase_spans(df: pd.DataFrame) -> list[tuple[pd.Timestamp, pd.Timestamp, str]]:
    if "enso_phase" not in df.columns or df.empty:
        return []
    spans = []
    phases = df.enso_phase.fillna("Neutral").astype(str).to_numpy()
    dates = df.date.to_numpy()
    start = 0
    for i in range(1, len(phases) + 1):
        if i == len(phases) or phases[i] != phases[start]:
            phase = phases[start]
            if phase in ("El_Nino", "La_Nina"):
                spans.append((pd.Timestamp(dates[start]), pd.Timestamp(dates[i - 1]) + pd.Timedelta(days=28), phase))
            start = i
    return spans


def render(root: Path = ROOT) -> None:
    render_page_header(
        "DATA · MONTHLY",
        "Time Series Explorer",
        "Compare climate, rainfall, food prices, and macro controls over time. Each variable keeps its own unit and scale.",
    )
    df = load_monthly_master(root)
    if df is None or df.empty:
        render_unavailable("Monthly master dataset", "The processed monthly master is missing or empty.")
        return
    available = {label: col for label, col in EXPLORER_VARS.items() if col in df.columns}
    if not available:
        render_unavailable("Explorer variables", "No configured columns are present in the monthly master.")
        return

    min_date, max_date = df.date.min().date(), df.date.max().date()
    default_series = [x for x in ["Food CPI · % YoY", "Pakistan SPI-3 · SD", "RONI · °C anomaly"] if x in available]

    with st.container(border=True):
        left, right = st.columns([2.2, 1])
        with left:
            selected = st.multiselect(
                "Series",
                options=list(available),
                default=default_series,
                max_selections=5,
            )
        with right:
            show_enso = st.toggle("ENSO episode shading", value=True)
            show_events = st.toggle("Show flood-event markers", value=True)
        c_slider, c_drought = st.columns([2.2, 1])
        with c_slider:
            date_range = st.slider(
                "Date window",
                min_value=min_date,
                max_value=max_date,
                value=(max(min_date, pd.Timestamp("2008-01-01").date()), max_date),
                format="YYYY-MM",
            )
        with c_drought:
            drought = st.toggle("Mark SPI-3 drought months (≤ −1 SD)", value=True)

    sub = df[(df.date.dt.date >= date_range[0]) & (df.date.dt.date <= date_range[1])].copy()

    primary_spark = None
    primary_val = "—"
    primary_label = "Selected Series"
    if selected:
        p_label = selected[0]
        p_col = available[p_label]
        valid_p = sub[p_col].dropna()
        primary_label = p_label.split("·")[0].strip()
        if not valid_p.empty:
            unit = p_label.split("·")[-1].strip()
            primary_val = f"{valid_p.iloc[-1]:.2f} {unit}"
            primary_spark = valid_p.tail(24).tolist()

    render_kpi_row(
        [
            {"label": "Observed Months", "value": f"{len(sub):,}", "delta": f"of {len(df):,} total"},
            {"label": "Coverage Begins", "value": min_date.strftime("%b %Y"), "delta": "Master start"},
            {"label": "Latest Month", "value": max_date.strftime("%b %Y"), "delta": "Master end"},
            {"label": f"{primary_label} (Latest)", "value": primary_val, "sparkline": primary_spark, "tone": "positive"},
        ]
    )

    if not selected:
        st.info("Choose one or more series to display.")
        return

    fig = make_subplots(
        rows=len(selected),
        cols=1,
        shared_xaxes=True,
        vertical_spacing=min(0.05, 0.14 / max(1, len(selected) - 1)),
        subplot_titles=selected,
    )
    colors = [TOKENS["green"], TOKENS["pink"], TOKENS["charcoal"], TOKENS["blue"], TOKENS["amber"]]
    for i, label in enumerate(selected, 1):
        col = available[label]
        fig.add_trace(
            go.Scatter(
                x=sub.date,
                y=sub[col],
                mode="lines",
                name=label,
                line=dict(color=colors[(i - 1) % len(colors)], width=2),
                connectgaps=False,
                hovertemplate="%{x|%b %Y}<br>%{y:.3f}<extra>%{fullData.name}</extra>",
            ),
            row=i,
            col=1,
        )
        unit = label.split("·")[-1].strip()
        fig.update_yaxes(
            title_text=unit,
            row=i,
            col=1,
            zeroline=("anomaly" in label.lower() or "spi" in label.lower()),
            zerolinecolor=TOKENS["border"],
        )
        if drought and col == "spi_3":
            d = sub[sub.spi_3 <= -1.0]
            fig.add_trace(
                go.Scatter(
                    x=d.date,
                    y=d.spi_3,
                    mode="markers",
                    name="SPI-3 ≤ −1",
                    marker=dict(color=TOKENS["pink"], size=5.5, symbol="circle"),
                    hovertemplate="Drought month<br>%{x|%b %Y}<br>SPI-3 %{y:.2f}<extra></extra>",
                ),
                row=i,
                col=1,
            )

    if show_enso:
        for start, end, phase in _phase_spans(sub):
            color = "rgba(216, 91, 131, 0.08)" if phase == "El_Nino" else "rgba(84, 124, 203, 0.08)"
            fig.add_vrect(x0=start, x1=end, fillcolor=color, line_width=0, layer="below", row="all", col=1)
    if show_events and "flood_dummy" in sub.columns:
        for dt in sub.loc[sub.flood_dummy.eq(1), "date"]:
            fig.add_vline(x=dt, line_dash="dot", line_color=TOKENS["amber"], line_width=1, row="all", col=1)

    fig.update_layout(
        height=max(360, 205 * len(selected)),
        showlegend=False,
        margin=dict(l=44, r=18, t=36, b=36),
        hovermode="x unified",
    )
    apply_plotly_theme(fig)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False, "scrollZoom": True})
    st.caption("Sources: NOAA CPC RONI, DWD GPCC v2025, World Bank / PBS CPI, SBP, and World Bank Pink Sheet. Coverage and data availability vary by series.")


if __name__ == "__main__":
    render()
