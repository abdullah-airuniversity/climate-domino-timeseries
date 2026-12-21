"""Overview page: registered evidence and primary time-series overview."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from dashboard.components.data_loader import (
    ROOT,
    load_monthly_master,
    load_registered_table,
    load_registered_text,
    render_unavailable,
)
from dashboard.components.theme import (
    TOKENS,
    apply_plotly_theme,
    render_kpi_row,
    render_page_header,
    render_section_header,
)


def _registered_metric(
    result_id: str,
    *,
    root: Path,
    row_filter: dict[str, object],
    value_column: str,
    formatter,
    fallback: str = "—",
) -> str:
    """Read and format one value from a registered results table."""
    table = load_registered_table(result_id, root)
    if table is None or value_column not in table:
        return fallback
    selected = table
    for column, value in row_filter.items():
        if column not in selected:
            return fallback
        selected = selected.loc[selected[column].eq(value)]
    if selected.empty:
        return fallback
    return formatter(selected.iloc[0][value_column])


def _render_overview_chart(df: pd.DataFrame) -> None:
    """Render the primary dual-axis overview time-series chart."""
    hdr_left, hdr_right = st.columns([2, 1])
    with hdr_left:
        render_section_header(
            "Climate & Food Price Trajectory",
            "Pakistan Food CPI YoY (%) vs. ENSO RONI (°C anomaly)",
        )
    with hdr_right:
        window = st.segmented_control(
            "Range",
            options=["5Y", "10Y", "All"],
            default="10Y",
            label_visibility="collapsed",
        )

    max_date = df["date"].max()
    if window == "5Y":
        sub = df[df["date"] >= max_date - pd.DateOffset(years=5)].copy()
    elif window == "10Y":
        sub = df[df["date"] >= max_date - pd.DateOffset(years=10)].copy()
    else:
        sub = df.copy()

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if "food_cpi_yoy_pct" in sub.columns:
        cpi = sub.dropna(subset=["food_cpi_yoy_pct"])
        fig.add_trace(
            go.Scatter(
                x=cpi["date"],
                y=cpi["food_cpi_yoy_pct"],
                mode="lines",
                name="Food CPI YoY (%)",
                line=dict(color=TOKENS["red"], width=2.2),
                fill="tozeroy",
                fillcolor="rgba(217, 78, 78, 0.05)",
                hovertemplate="%{x|%b %Y}<br>Food CPI YoY: %{y:.1f}%<extra></extra>",
            ),
            secondary_y=False,
        )
    if "roni" in sub.columns:
        roni = sub.dropna(subset=["roni"])
        fig.add_trace(
            go.Scatter(
                x=roni["date"],
                y=roni["roni"],
                mode="lines",
                name="ENSO RONI (°C)",
                line=dict(color=TOKENS["blue"], width=1.8),
                hovertemplate="%{x|%b %Y}<br>RONI: %{y:+.2f} °C<extra></extra>",
            ),
            secondary_y=True,
        )

    fig.update_yaxes(title_text="Food CPI YoY (%)", secondary_y=False)
    fig.update_yaxes(
        title_text="RONI (°C)",
        secondary_y=True,
        showgrid=False,
        zeroline=True,
        zerolinecolor=TOKENS["border"],
    )
    fig.update_layout(height=390, margin=dict(l=44, r=44, t=16, b=52))
    apply_plotly_theme(fig)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    st.caption("Sources: NOAA CPC RONI and Pakistan Bureau of Statistics / World Bank Food CPI.")


def render(root: Path = ROOT) -> None:
    render_page_header(
        "CLIMATE DOMINO · OVERVIEW",
        "Climate Signals & Food-System Outcomes",
        "Registered time-series evidence across ENSO, rainfall, agricultural production, commodity prices, and inflation.",
    )

    rabi_value = _registered_metric(
        "T-PAK-02",
        root=root,
        row_filter={"region": "Pakistan", "season": "Rabi"},
        value_column="effect_mm_per_roni_c",
        formatter=lambda value: f"{value:+.1f} mm/°C",
    )
    rabi_q = _registered_metric(
        "T-PAK-02",
        root=root,
        row_filter={"region": "Pakistan", "season": "Rabi"},
        value_column="pvalue_bh",
        formatter=lambda value: f"BH q = {value:.3f}",
    )

    global_table = load_registered_table("T-GLB-03", root)
    global_hits = "—"
    global_ratio = None
    if global_table is not None and "pvalue_bh" in global_table and len(global_table) > 0:
        sig_count = int((global_table["pvalue_bh"] < 0.05).sum())
        global_hits = f"{sig_count} / {len(global_table)}"
        global_ratio = sig_count / len(global_table)

    forecast_comp = load_registered_table("T-FCST-03", root)
    forecast_wins = "—"
    forecast_ratio = None
    if forecast_comp is not None and {"comparison", "p_fdr_bh"}.issubset(forecast_comp.columns):
        climate = forecast_comp.loc[forecast_comp["comparison"].eq("sarimax_climate_controls_vs_sarima")]
        if not climate.empty:
            win_count = int((climate["p_fdr_bh"] < 0.05).sum())
            forecast_wins = f"{win_count} / {len(climate)}"
            forecast_ratio = win_count / len(climate)

    mm = load_monthly_master(root)
    cpi_spark = None
    cpi_latest = "—"
    cpi_delta = "Latest Food CPI YoY"
    cpi_tone = "caution"
    if mm is not None and "food_cpi_yoy_pct" in mm.columns:
        valid_cpi = mm["food_cpi_yoy_pct"].dropna()
        if not valid_cpi.empty:
            cpi_latest = f"{valid_cpi.iloc[-1]:.1f}%"
            cpi_spark = valid_cpi.tail(24).tolist()
            if len(valid_cpi) >= 2:
                diff = valid_cpi.iloc[-1] - valid_cpi.iloc[-2]
                cpi_delta = f"{diff:+.1f} pp vs prior month"
                cpi_tone = "negative" if diff > 0.05 else ("positive" if diff < -0.05 else "neutral")

    render_kpi_row(
        [
            {
                "label": "Food CPI YoY (Latest)",
                "value": cpi_latest,
                "delta": cpi_delta,
                "sparkline": cpi_spark,
                "tone": cpi_tone,
            },
            {
                "label": "Pakistan Rabi Rainfall",
                "value": rabi_value,
                "delta": rabi_q,
                "tone": "neutral",
            },
            {
                "label": "Global Rainfall Hits",
                "value": global_hits,
                "delta": "BH-significant regions",
                "progress": global_ratio,
                "tone": "positive" if global_ratio is not None and global_ratio >= 0.5 else "caution",
            },
            {
                "label": "Climate Forecast Edge",
                "value": forecast_wins,
                "delta": "Horizons vs. SARIMA",
                "progress": forecast_ratio,
                "tone": "positive" if forecast_ratio is not None and forecast_ratio >= 0.5 else "caution",
            },
        ]
    )

    main_col, insight_col = st.columns([2.35, 1.0], gap="large")

    with main_col:
        if mm is not None and not mm.empty:
            _render_overview_chart(mm)
        else:
            render_unavailable(
                "Monthly master dataset",
                "The processed monthly master is missing or empty.",
            )

    with insight_col:
        st.markdown(
            '<div class="insight-panel">'
            '<div class="insight-heading">Analysis Chain</div>'
            '<div class="chain-list">'
            '<div class="chain-row"><div class="chain-row-left"><span class="chain-idx">01</span><div><div class="chain-title">ENSO</div><div class="chain-meta">RONI · monthly</div></div></div><span class="status-pill neutral">Driver</span></div>'
            '<div class="chain-row"><div class="chain-row-left"><span class="chain-idx">02</span><div><div class="chain-title">Rainfall</div><div class="chain-meta">Anomalies · SPI-3</div></div></div><span class="status-pill green">Selected signal</span></div>'
            '<div class="chain-row"><div class="chain-row-left"><span class="chain-idx">03</span><div><div class="chain-title">Agriculture</div><div class="chain-meta">Production · yield</div></div></div><span class="status-pill amber">Limited</span></div>'
            '<div class="chain-row"><div class="chain-row-left"><span class="chain-idx">04</span><div><div class="chain-title">Food prices</div><div class="chain-meta">Commodities · CPI</div></div></div><span class="status-pill neutral">Macro-led</span></div>'
            '<div class="chain-row"><div class="chain-row-left"><span class="chain-idx">05</span><div><div class="chain-title">Inflation & policy</div><div class="chain-meta">CPI · SBP rate</div></div></div><span class="status-pill neutral">Endogenous</span></div>'
            '</div>'
            '<div class="verdict-box">'
            '<div class="verdict-label">Evidence Summary</div>'
            '<div class="verdict-title">Signals vary across links; full domino chain is not established.</div>'
            '<p class="verdict-copy">Selected rainfall associations are observed, while crop, commodity-price, lunar, and climate-forecast links are limited or unsupported in the tested samples.</p>'
            '</div>'
            '</div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    with st.expander("Read the registered research story"):
        story = load_registered_text("S-STORY-01", root)
        if story is None:
            render_unavailable(
                "Registered story",
                "S-STORY-01 is missing from the results registry or the report file is unavailable.",
            )
        else:
            st.markdown(story)


if __name__ == "__main__":
    render()
