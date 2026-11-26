"""Streamlit dashboard entrypoint for DS-473 Climate Domino."""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

st.set_page_config(
    page_title="Climate Domino — Moon to Kitchen Explorer",
    page_icon="🌙",
    layout="wide",
)

PAGES = [
    st.Page(str(ROOT / "dashboard" / "pages" / "p01_story.py"), title="1. Story", icon="📖"),
    st.Page(str(ROOT / "dashboard" / "pages" / "p02_explorer.py"), title="2. Explorer", icon="📈"),
    st.Page(str(ROOT / "dashboard" / "pages" / "p03_moon_clock.py"), title="3. Moon Clock", icon="🌙"),
    st.Page(str(ROOT / "dashboard" / "pages" / "p04_domino_simulator.py"), title="4. Domino Simulator", icon="🎛️"),
    st.Page(str(ROOT / "dashboard" / "pages" / "p05_forecast.py"), title="5. Forecast", icon="🔮"),
    st.Page(str(ROOT / "dashboard" / "pages" / "p06_findings.py"), title="6. Findings", icon="📊"),
    st.Page(str(ROOT / "dashboard" / "pages" / "p07_global_map.py"), title="7. Global Map", icon="🗺️"),
]

nav = st.navigation(PAGES)
st.sidebar.markdown("---")
st.sidebar.caption("Read-only dashboard backed by `results/registry.json` and `data/processed/`.")
nav.run()
