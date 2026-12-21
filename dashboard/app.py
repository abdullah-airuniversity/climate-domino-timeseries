"""Streamlit dashboard entrypoint for DS-473 Climate Domino."""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components.theme import apply_app_theme

st.set_page_config(
    page_title="Climate Domino | Time Series Analytics",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_app_theme()

st.sidebar.markdown(
    '<div class="brand-lockup">'
    '<div class="brand-mark">CD</div>'
    '<div>'
    '<div class="brand-name">Climate Domino</div>'
    '<div class="brand-sub">Time Series Analytics</div>'
    '</div>'
    '</div>',
    unsafe_allow_html=True,
)

PAGES = {
    "Analytics": [
        st.Page(str(ROOT / "dashboard" / "pages" / "p01_story.py"), title="Overview"),
        st.Page(str(ROOT / "dashboard" / "pages" / "p02_explorer.py"), title="Time Series Explorer"),
        st.Page(str(ROOT / "dashboard" / "pages" / "p05_forecast.py"), title="Forecasts"),
        st.Page(str(ROOT / "dashboard" / "pages" / "p04_domino_simulator.py"), title="Shock Simulator"),
    ],
    "Evidence & Geography": [
        st.Page(str(ROOT / "dashboard" / "pages" / "p06_findings.py"), title="Findings"),
        st.Page(str(ROOT / "dashboard" / "pages" / "p07_global_map.py"), title="Global Patterns"),
        st.Page(str(ROOT / "dashboard" / "pages" / "p03_moon_clock.py"), title="Lunar Cycle"),
    ],
}

nav = st.navigation(PAGES)
st.sidebar.markdown("---")
st.sidebar.caption("Registered time-series evidence across ENSO, rainfall, crops, food prices, and inflation.")
nav.run()
