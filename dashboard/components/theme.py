"""Minimalist light SaaS analytics design system for the Climate Domino dashboard."""
from __future__ import annotations

import html
from typing import Sequence

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# Design system color tokens
TOKENS = {
    "page_bg": "#F3F4F5",
    "surface": "#FFFFFF",
    "surface_subtle": "#FAFBFA",
    "text_primary": "#202322",
    "text_secondary": "#737A76",
    "text_muted": "#A0A6A2",
    "border": "#E8EBE9",
    "green": "#20BF68",
    "green_soft": "#E8F7EE",
    "pink": "#D94E4E",
    "charcoal": "#303936",
    "amber": "#E8B52E",
    "amber_soft": "#FDF7E6",
    "blue": "#547CCB",
    "red": "#D94E4E",
}

# Backwards-compatible semantic palette mapping for chart modules
PALETTE = {
    "canvas": TOKENS["page_bg"],
    "sidebar": TOKENS["surface"],
    "panel": TOKENS["surface"],
    "panel_alt": TOKENS["surface_subtle"],
    "border": TOKENS["border"],
    "text": TOKENS["text_primary"],
    "secondary": TOKENS["text_secondary"],
    "muted": TOKENS["text_muted"],
    "teal": TOKENS["green"],
    "green": TOKENS["green"],
    "green_soft": TOKENS["green_soft"],
    "coral": TOKENS["pink"],
    "pink": TOKENS["pink"],
    "charcoal": TOKENS["charcoal"],
    "gold": TOKENS["amber"],
    "amber": TOKENS["amber"],
    "blue": TOKENS["blue"],
    "violet": TOKENS["charcoal"],
    "red": TOKENS["red"],
}

_COLORWAY = [
    TOKENS["green"],
    TOKENS["red"],
    TOKENS["charcoal"],
    TOKENS["blue"],
    TOKENS["amber"],
]

_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Inter:wght@400;500;600;700&display=swap');

:root {{
    color-scheme: light;
    --cd-page-bg: {TOKENS['page_bg']};
    --cd-surface: {TOKENS['surface']};
    --cd-surface-subtle: {TOKENS['surface_subtle']};
    --cd-text-primary: {TOKENS['text_primary']};
    --cd-text-secondary: {TOKENS['text_secondary']};
    --cd-text-muted: {TOKENS['text_muted']};
    --cd-border: {TOKENS['border']};
    --cd-green: {TOKENS['green']};
    --cd-green-soft: {TOKENS['green_soft']};
    --cd-pink: {TOKENS['pink']};
    --cd-charcoal: {TOKENS['charcoal']};
    --cd-amber: {TOKENS['amber']};
    --cd-blue: {TOKENS['blue']};
}}

html, body, [class*="css"], button, input, textarea, select {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif !important;
    color: var(--cd-text-primary);
}}

h1, h2, h3, .page-title, .section-title, .insight-heading {{
    font-family: 'DM Sans', 'Inter', sans-serif !important;
    letter-spacing: -0.025em;
}}

.material-symbols-rounded, .material-symbols-outlined, [data-testid="stIconMaterial"] {{
    font-family: 'Material Symbols Rounded' !important;
    font-weight: normal !important;
    font-style: normal !important;
    letter-spacing: normal !important;
    text-transform: none !important;
    white-space: nowrap !important;
    font-feature-settings: 'liga' !important;
    font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24;
}}

/* Outer pale neutral canvas */
[data-testid="stAppViewContainer"] {{
    background-color: var(--cd-page-bg);
    color: var(--cd-text-primary);
}}

[data-testid="stHeader"] {{
    background-color: rgba(243, 244, 245, 0.85);
    backdrop-filter: blur(4px);
}}

/* White main application workspace */
[data-testid="stMain"] > div {{
    background-color: var(--cd-surface);
    border: 1px solid var(--cd-border);
    border-radius: 8px;
    padding: 24px 32px 32px;
    margin: 12px auto 24px;
    max-width: 1440px;
    box-shadow: 0 1px 3px rgba(32, 35, 34, 0.03);
}}

/* Quiet left navigation rail */
[data-testid="stSidebar"] {{
    background-color: var(--cd-surface);
    border-right: 1px solid var(--cd-border);
}}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {{
    color: var(--cd-text-secondary);
}}

[data-testid="stSidebarNav"] {{
    padding-top: 4px;
}}

[data-testid="stSidebarNav"] a {{
    border-radius: 6px;
    margin: 2px 8px;
    padding: 6px 10px;
    color: var(--cd-text-secondary);
    font-size: 13px;
    font-weight: 500;
    transition: background-color 0.15s ease, color 0.15s ease;
}}

[data-testid="stSidebarNav"] a:hover {{
    background-color: var(--cd-surface-subtle);
    color: var(--cd-text-primary);
}}

[data-testid="stSidebarNav"] a[aria-current="page"] {{
    background-color: var(--cd-green-soft);
    color: var(--cd-text-primary);
    font-weight: 600;
    border-left: 2px solid var(--cd-green);
}}

/* Brand lockup in left rail */
.brand-lockup {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 4px 4px 14px;
    margin-bottom: 8px;
    border-bottom: 1px solid var(--cd-border);
}}

.brand-mark {{
    display: grid;
    place-items: center;
    width: 30px;
    height: 30px;
    border-radius: 6px;
    background-color: var(--cd-green);
    color: #FFFFFF;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.04em;
    flex-shrink: 0;
}}

.brand-name {{
    color: var(--cd-text-primary);
    font-size: 13px;
    font-weight: 600;
    letter-spacing: -0.01em;
    line-height: 1.25;
}}

.brand-sub {{
    color: var(--cd-text-muted);
    font-size: 10px;
    font-weight: 500;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    margin-top: 2px;
}}

/* Page header */
.page-header {{
    margin: 0 0 20px;
    padding: 0 0 14px;
    border-bottom: 1px solid var(--cd-border);
}}

.page-eyebrow {{
    color: var(--cd-text-muted);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin: 0 0 4px;
}}

.page-title {{
    color: var(--cd-text-primary);
    font-size: 22px;
    font-weight: 600;
    letter-spacing: -0.02em;
    line-height: 1.25;
    margin: 0;
}}

.page-subtitle {{
    color: var(--cd-text-secondary);
    font-size: 13px;
    line-height: 1.5;
    margin: 6px 0 0;
    max-width: 820px;
}}

/* Section headers */
.section-header {{
    margin: 4px 0 12px;
}}

.section-title {{
    color: var(--cd-text-primary);
    font-size: 16px;
    font-weight: 600;
    letter-spacing: -0.01em;
    margin: 0;
}}

.section-subtitle {{
    color: var(--cd-text-secondary);
    font-size: 12px;
    margin: 2px 0 0;
}}

/* KPI row (Reference A style: clean white surface, thin vertical dividers, tabular nums) */
.kpi-strip {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    background-color: var(--cd-surface);
    border: 1px solid var(--cd-border);
    border-radius: 6px;
    margin: 0 0 20px;
    overflow: hidden;
}}

.kpi-cell {{
    padding: 14px 18px;
    border-right: 1px solid var(--cd-border);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 6px;
}}

.kpi-cell:last-child {{
    border-right: none;
}}

.kpi-label {{
    color: var(--cd-text-secondary);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    line-height: 1.3;
}}

.kpi-main {{
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 10px;
}}

.kpi-value {{
    color: var(--cd-text-primary);
    font-size: 20px;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.02em;
    line-height: 1.15;
}}

.kpi-cell.tone-positive .kpi-value {{ color: #168A4A; }}
.kpi-cell.tone-negative .kpi-value {{ color: {TOKENS['red']}; }}
.kpi-cell.tone-caution .kpi-value {{ color: #9A720F; }}

.kpi-delta {{
    font-size: 11px;
    font-weight: 500;
    font-variant-numeric: tabular-nums;
    color: var(--cd-text-secondary);
}}

.kpi-delta.positive {{
    color: var(--cd-green);
}}

.kpi-delta.negative {{
    color: {TOKENS['red']};
}}

.kpi-progress-track {{
    width: 100%;
    height: 4px;
    background: linear-gradient(90deg, #E8B52E 0%, #DCE85A 34%, #20BF68 67%, #D94E4E 100%);
    border-radius: 2px;
    overflow: hidden;
    margin-top: 2px;
}}

.kpi-progress-fill {{
    height: 100%;
    background: rgba(255,255,255,.72);
    border-radius: 2px;
}}

/* Right-side insight panel & chain list */
.insight-panel {{
    border-left: 1px solid var(--cd-border);
    padding-left: 20px;
}}

.insight-heading {{
    color: var(--cd-text-primary);
    font-size: 13px;
    font-weight: 600;
    margin: 0 0 10px;
}}

.chain-list {{
    display: flex;
    flex-direction: column;
    border-top: 1px solid var(--cd-border);
    margin-bottom: 16px;
}}

.chain-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 9px 0;
    border-bottom: 1px solid var(--cd-border);
}}

.chain-row-left {{
    display: flex;
    align-items: center;
    gap: 10px;
}}

.chain-idx {{
    color: var(--cd-text-muted);
    font-size: 11px;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    width: 18px;
}}

.chain-title {{
    color: var(--cd-text-primary);
    font-size: 13px;
    font-weight: 500;
}}

.chain-meta {{
    color: var(--cd-text-muted);
    font-size: 11px;
}}

.status-pill {{
    display: inline-block;
    padding: 2px 7px;
    border-radius: 4px;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.02em;
    white-space: nowrap;
}}

.status-pill.green {{
    background-color: var(--cd-green-soft);
    color: #168A4A;
}}

.status-pill.amber {{
    background-color: {TOKENS['amber_soft']};
    color: #9A720F;
}}

.status-pill.red {{
    background-color: #FCEBEC;
    color: #B83A3A;
}}

.status-pill.neutral {{
    background-color: var(--cd-page-bg);
    color: var(--cd-text-secondary);
}}

.verdict-box {{
    background-color: var(--cd-surface-subtle);
    border: 1px solid var(--cd-border);
    border-left: 3px solid var(--cd-green);
    border-radius: 6px;
    padding: 12px 14px;
}}

.verdict-label {{
    color: var(--cd-text-muted);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
}}

.verdict-title {{
    color: var(--cd-text-primary);
    font-size: 13px;
    font-weight: 600;
    margin: 4px 0;
    line-height: 1.35;
}}

.verdict-copy {{
    color: var(--cd-text-secondary);
    font-size: 12px;
    line-height: 1.5;
    margin: 0;
}}

/* Streamlit native metrics, charts, tables, controls */
[data-testid="stMetric"] {{
    background-color: var(--cd-surface);
    border: 1px solid var(--cd-border);
    padding: 12px 16px;
    border-radius: 6px;
}}

[data-testid="stMetricLabel"] p {{
    color: var(--cd-text-secondary) !important;
    font-size: 10px !important;
    font-weight: 600 !important;
    letter-spacing: 0.06em;
    text-transform: uppercase;
}}

[data-testid="stMetricValue"] {{
    color: var(--cd-text-primary) !important;
    font-size: 20px !important;
    font-weight: 700 !important;
    font-variant-numeric: tabular-nums;
}}

[data-testid="stMetricDelta"] {{
    font-size: 11px !important;
    font-variant-numeric: tabular-nums;
}}

[data-testid="stPlotlyChart"] {{
    background-color: var(--cd-surface);
    border: none;
    border-radius: 6px;
    padding: 0;
}}

[data-testid="stDataFrame"] {{
    border: 1px solid var(--cd-border);
    border-radius: 6px;
    overflow: hidden;
}}

[data-testid="stExpander"] {{
    background-color: var(--cd-surface-subtle);
    border: 1px solid var(--cd-border);
    border-radius: 6px;
}}

[data-testid="stTabs"] [role="tablist"] {{
    border-bottom: 1px solid var(--cd-border);
    gap: 12px;
}}

[data-testid="stTabs"] button {{
    color: var(--cd-text-secondary);
    font-size: 13px;
    font-weight: 500;
    padding-bottom: 8px;
}}

[data-testid="stTabs"] button[aria-selected="true"] {{
    color: var(--cd-text-primary);
    font-weight: 600;
    border-bottom: 2px solid var(--cd-green);
}}

.stButton > button, [data-testid="stDownloadButton"] button {{
    background-color: var(--cd-surface);
    color: var(--cd-text-primary);
    border: 1px solid var(--cd-border);
    border-radius: 6px;
    font-size: 12px;
    font-weight: 500;
    padding: 5px 12px;
}}

.stButton > button:hover, [data-testid="stDownloadButton"] button:hover {{
    background-color: var(--cd-surface-subtle);
    border-color: var(--cd-text-muted);
    color: var(--cd-text-primary);
}}

[data-baseweb="select"] > div, [data-baseweb="input"] > div {{
    background-color: var(--cd-surface) !important;
    border-color: var(--cd-border) !important;
    border-radius: 6px !important;
    font-size: 13px !important;
}}

[data-testid="stCaptionContainer"] {{
    color: var(--cd-text-muted);
    font-size: 11px;
}}

hr {{
    border-color: var(--cd-border);
    margin: 16px 0;
}}

.small-label {{
    color: var(--cd-text-secondary);
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-size: 10px;
    font-weight: 600;
    margin-bottom: 8px;
}}

@media (max-width: 900px) {{
    [data-testid="stMain"] > div {{
        padding: 16px 16px 24px;
        margin: 0;
        border-radius: 0;
        border-left: none;
        border-right: none;
    }}
    .insight-panel {{
        border-left: none;
        border-top: 1px solid var(--cd-border);
        padding-left: 0;
        padding-top: 16px;
        margin-top: 16px;
    }}
    .kpi-cell {{
        border-right: none;
        border-bottom: 1px solid var(--cd-border);
    }}
    .kpi-cell:last-child {{
        border-bottom: none;
    }}
}}
</style>
"""


def _register_plotly_template() -> None:
    pio.templates["climate_domino"] = go.layout.Template(
        layout=go.Layout(
            paper_bgcolor=TOKENS["surface"],
            plot_bgcolor=TOKENS["surface"],
            font=dict(
                family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, Arial, sans-serif",
                color=TOKENS["text_primary"],
                size=12,
            ),
            title=dict(
                font=dict(size=15, color=TOKENS["text_primary"]),
                x=0,
                xanchor="left",
            ),
            colorway=_COLORWAY,
            hoverlabel=dict(
                bgcolor=TOKENS["surface"],
                bordercolor=TOKENS["border"],
                font=dict(color=TOKENS["text_primary"], size=12),
            ),
            xaxis=dict(
                showgrid=False,
                zeroline=False,
                linecolor=TOKENS["border"],
                linewidth=1,
                tickfont=dict(color=TOKENS["text_muted"], size=11),
                title_font=dict(color=TOKENS["text_secondary"], size=11),
            ),
            yaxis=dict(
                showgrid=True,
                gridcolor="#EEF1EF",
                gridwidth=1,
                zeroline=False,
                linecolor=TOKENS["border"],
                tickfont=dict(color=TOKENS["text_muted"], size=11),
                title_font=dict(color=TOKENS["text_secondary"], size=11),
            ),
            legend=dict(
                bgcolor="rgba(255,255,255,0)",
                font=dict(color=TOKENS["text_secondary"], size=11),
                orientation="h",
                yanchor="top",
                y=-0.16,
                xanchor="left",
                x=0,
            ),
            margin=dict(l=44, r=18, t=44, b=56),
        )
    )
    pio.templates.default = "climate_domino"


def apply_app_theme() -> None:
    _register_plotly_template()
    st.markdown(_CSS, unsafe_allow_html=True)


def render_page_header(eyebrow: str, title: str, subtitle: str) -> None:
    apply_app_theme()
    st.markdown(
        f'<div class="page-header">'
        f'<p class="page-eyebrow">{html.escape(eyebrow)}</p>'
        f'<h1 class="page-title">{html.escape(title)}</h1>'
        f'<p class="page-subtitle">{html.escape(subtitle)}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_section_header(title: str, subtitle: str | None = None) -> None:
    sub_html = f'<p class="section-subtitle">{html.escape(subtitle)}</p>' if subtitle else ""
    st.markdown(
        f'<div class="section-header"><h2 class="section-title">{html.escape(title)}</h2>{sub_html}</div>',
        unsafe_allow_html=True,
    )


def _sparkline_svg(values: Sequence[float], color: str = TOKENS["green"], width: int = 72, height: int = 24) -> str:
    clean = [float(v) for v in values if v is not None]
    if len(clean) < 2:
        return ""
    lo, hi = min(clean), max(clean)
    span = (hi - lo) if hi != lo else 1.0
    step = width / (len(clean) - 1)
    pts = []
    for idx, val in enumerate(clean):
        x = round(idx * step, 1)
        y = round(height - 2 - ((val - lo) / span) * (height - 4), 1)
        pts.append(f"{x},{y}")
    points_str = " ".join(pts)
    return (
        f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        f'<polyline fill="none" stroke="{color}" stroke-width="1.6" '
        f'stroke-linecap="round" stroke-linejoin="round" points="{points_str}"/>'
        f'</svg>'
    )


def render_kpi_row(items: list[dict[str, object]]) -> None:
    """Render a compact horizontal row of KPI cells separated by thin dividers."""
    cells: list[str] = []
    for item in items:
        label = html.escape(str(item.get("label", "")))
        value = html.escape(str(item.get("value", "—")))
        delta = item.get("delta")
        tone = str(item.get("tone", "neutral"))
        spark = item.get("sparkline")
        progress = item.get("progress")

        spark_color = TOKENS["red"] if tone == "negative" else (TOKENS["amber"] if tone == "caution" else TOKENS["green"])
        spark_html = _sparkline_svg(spark, color=spark_color) if spark else ""
        delta_cls = "positive" if tone == "positive" else ("negative" if tone == "negative" else "")
        delta_html = f'<div class="kpi-delta {delta_cls}">{html.escape(str(delta))}</div>' if delta else ""

        progress_html = ""
        if isinstance(progress, (int, float)):
            pct = max(0.0, min(100.0, float(progress) * 100.0))
            progress_html = (
                f'<div class="kpi-progress-track">'
                f'<div class="kpi-progress-fill" style="width:{pct:.1f}%"></div>'
                f'</div>'
            )

        cells.append(
            f'<div class="kpi-cell tone-{html.escape(tone)}">'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-main"><div class="kpi-value">{value}</div>{spark_html}</div>'
            f'{delta_html}{progress_html}'
            f'</div>'
        )
    st.markdown(f'<div class="kpi-strip">{"".join(cells)}</div>', unsafe_allow_html=True)


def apply_plotly_theme(fig: go.Figure, *, height: int | None = None) -> go.Figure:
    _register_plotly_template()
    fig.update_layout(
        template="climate_domino",
        hovermode="x unified",
        transition_duration=150,
    )
    if height is not None:
        fig.update_layout(height=height)
    return fig
