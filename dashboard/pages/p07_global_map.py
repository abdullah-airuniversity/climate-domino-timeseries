"""Page 7: Global Map — exploratory ENSO-phase rainfall effects by region."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard.components.theme import TOKENS, apply_plotly_theme, render_page_header

from dashboard.components.data_loader import ROOT, get_entry, load_registered_table, render_unavailable

PAKISTAN_CENTROID = (69.3, 30.4)


def _region_coords(root: Path) -> dict[str, tuple[float, float]]:
    entry = get_entry("T-GLB-01", root) or {}
    boxes = entry.get("params", {}).get("regional_boxes", {})
    coords: dict[str, tuple[float, float]] = {}
    for region, spec in boxes.items():
        bounds = spec.get("bounds")
        if bounds and len(bounds) == 4:
            coords[region] = ((bounds[0] + bounds[2]) / 2.0, (bounds[1] + bounds[3]) / 2.0)
        elif region == "Pakistan":
            coords[region] = PAKISTAN_CENTROID
    return coords


def render(root: Path = ROOT) -> None:
    render_page_header("GLOBAL PATTERNS · EXPLORATORY", "Exploratory ENSO-Phase Rainfall Effects", "Regional differences in rainfall across ENSO episodes. Symbols use approximate regional box centroids, not crop-area exposure.")

    omni = load_registered_table("T-GLB-03", root)
    comp = load_registered_table("T-GLB-04", root)
    if omni is None or comp is None:
        render_unavailable("Global rainfall tables (`T-GLB-03` / `T-GLB-04`)", "Registered Phase 8 global tables are missing.")
        return

    coords = _region_coords(root)
    phase_choice = st.radio("Select ENSO phase vs Neutral comparison", options=["El_Nino", "La_Nina"], horizontal=True)

    sub = comp[comp["phase"] == phase_choice].merge(
        omni[["region", "season", "pvalue_bh", "kruskal_statistic"]].rename(columns={"pvalue_bh": "omnibus_q_bh"}),
        on=["region", "season"],
        how="left",
    )
    sub["lon"] = sub["region"].map(lambda r: coords.get(r, (None, None))[0])
    sub["lat"] = sub["region"].map(lambda r: coords.get(r, (None, None))[1])
    plot_df = sub.dropna(subset=["lon", "lat"]).copy()

    # For regions with 2 seasons (Horn_of_Africa, Pakistan), let user choose or show largest |diff|
    season_mode = st.selectbox("Multi-season region display", options=["Show all region-seasons (offset slightly)", "Filter to one season per region (largest |diff|)"])
    if season_mode.startswith("Filter"):
        plot_df["abs_diff"] = plot_df["median_difference_mm"].abs()
        plot_df = plot_df.sort_values("abs_diff", ascending=False).drop_duplicates("region")
    else:
        dup_mask = plot_df.duplicated("region", keep="first")
        plot_df.loc[dup_mask, "lat"] = plot_df.loc[dup_mask, "lat"] - 3.0

    fig = go.Figure(
        go.Scattergeo(
            lon=plot_df["lon"],
            lat=plot_df["lat"],
            text=[
                f"{r.region} ({r.season})<br>"
                f"{phase_choice} vs Neutral median diff: {r.median_difference_mm:+.1f} mm<br>"
                f"Pairwise BH q: {r.pvalue_bh:.3f} | Omnibus BH q: {r.omnibus_q_bh:.3f}<br>"
                f"Episodes: {int(r.n_phase_units)} {phase_choice} vs {int(r.n_neutral_units)} Neutral"
                for _, r in plot_df.iterrows()
            ],
            hoverinfo="text",
            marker=dict(
                size=16,
                color=plot_df["median_difference_mm"],
                colorscale=[[0.0, TOKENS["pink"]], [0.5, TOKENS["page_bg"]], [1.0, TOKENS["green"]]],
                cmid=0,
                colorbar=dict(title="Median diff (mm)"),
                line=dict(color=TOKENS["charcoal"], width=1),
            ),
        )
    )
    fig.update_layout(
        title=f"Exploratory Episode-Level {phase_choice} vs Neutral Median Seasonal Rainfall Difference (mm)",
        geo=dict(
            showland=True,
            landcolor=TOKENS["surface_subtle"],
            showcountries=True,
            countrycolor=TOKENS["border"],
            bgcolor=TOKENS["surface"],
        ),
        height=470,
        margin=dict(t=50, b=10, l=10, r=10),
    )
    apply_plotly_theme(fig)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Registered Global Phase Comparisons (`T-GLB-04` & `T-GLB-03`)")
    st.dataframe(sub.drop(columns=["lon", "lat"]), use_container_width=True)


if __name__ == "__main__":
    render()
