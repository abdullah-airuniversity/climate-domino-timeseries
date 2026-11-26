"""Page 3: 18.6-year lunar nodal phase and Yasuda tide-year composite."""
from __future__ import annotations

from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from dashboard.components.data_loader import (
    ROOT,
    load_monthly_master,
    load_registered_json,
    load_registered_table,
    render_unavailable,
)


def render(root: Path = ROOT) -> None:
    st.title("3. Moon Clock: 18.6-Year Lunar Nodal Phase & ENSO Composite")
    st.caption(
        "Registered Phase 10 replication (`T-LUN-02`, `T-LUN-03`, `T-LUN-04`, `T-LUN-06`). "
        "Possible association only; deterministic lunar phase is not Granger-tested or used to forecast ENSO."
    )

    comp = load_registered_table("T-LUN-02", root)
    tests = load_registered_table("T-LUN-03", root)
    summ = load_registered_json("T-LUN-04", root)
    standstills = load_registered_table("T-LUN-06", root)

    if comp is None or summ is None:
        render_unavailable("Lunar composite results (`T-LUN-02` / `T-LUN-04`)", "Registered Phase 10 outputs are missing.")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("6-Bin Contrast (1871–2015)", f"{summ['primary_six_bins_vs_other_effect_c']:.3f} °C", f"BH q = {summ['primary_six_bins_vs_other_q_bh_all8']:.3f}")
    dir_q = None
    if tests is not None:
        row = tests.loc[(tests["source"] == "hadisst_based_nino34") & (tests["test"] == "registered_direction_score")]
        if not row.empty:
            dir_q = float(row["p_fdr_bh_all8"].iloc[0])
    c2.metric("Directional Score", f"{summ['registered_direction_score_c']:+.3f} °C", f"p={summ['registered_direction_p_surrogate_one_sided']:.3f}, BH q={dir_q:.3f}" if dir_q is not None else None)
    c3.metric("Effective Nodal Cycles", f"{summ['effective_cycles_in_sample']:.2f}", f"{summ['in_sample_years']} winters")
    c4.metric("Astronomical Node Period", f"{summ['astronomy']['node_longitude_period_years']:.3f} yr", f"Standstill mean {summ['astronomy']['standstill_interval_mean_years']:.3f} yr")

    color_map = {"El_Nino": "#c94c4c", "La_Nina": "#4477aa", "other": "#7f8c8d"}
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=comp["tide_year"],
            y=comp["mean_nino34_djf_c"],
            marker_color=[color_map.get(g, "#7f8c8d") for g in comp["registered_group"]],
            name="Observed DJF Niño 3.4 mean (°C)",
            customdata=comp[["n", "null_95_low_c", "null_95_high_c", "registered_group"]],
            hovertemplate="Tide-year %{x}<br>Mean: %{y:.3f} °C<br>Group: %{customdata[3]} (n=%{customdata[0]})<br>95% null band: [%{customdata[1]:.3f}, %{customdata[2]:.3f}]<extra></extra>",
        )
    )
    for _, r in comp.iterrows():
        fig.add_trace(
            go.Scatter(
                x=[r["tide_year"], r["tide_year"]],
                y=[r["null_95_low_c"], r["null_95_high_c"]],
                mode="lines",
                line=dict(color="black", width=2),
                showlegend=False,
                hoverinfo="skip",
            )
        )
    fig.add_hline(y=0, line_color="black", line_width=1)
    fig.update_layout(
        title="Historical DJF Niño 3.4 Composite by Yasuda Tide-Year (1871–2015) with 95% Phase-Randomized Null Bands",
        xaxis_title="Tide-year after maximum diurnal tide (year 0 at maximum)",
        yaxis_title="DJF Niño 3.4 anomaly (°C)",
        xaxis=dict(dtick=1),
        height=430,
    )
    st.plotly_chart(fig, use_container_width=True)

    col_left, col_right = st.columns(2)
    with col_left:
        st.subheader("18.6-Year Astronomical Nodal Clock")
        mm = load_monthly_master(root)
        if mm is not None and {"lunar_nodal_year", "roni"}.issubset(mm.columns):
            sub_mm = mm.dropna(subset=["lunar_nodal_year", "roni"]).copy()
            theta = (sub_mm["lunar_nodal_year"] / 18.613) * 360.0
            fig_clock = go.Figure(
                go.Scatterpolar(
                    r=sub_mm["roni"],
                    theta=theta,
                    mode="markers",
                    marker=dict(color=sub_mm["roni"], colorscale="RdBu_r", cmin=-2.0, cmax=2.0, size=5, opacity=0.75),
                    text=sub_mm["date"].dt.strftime("%Y-%m"),
                    hovertemplate="%{text}<br>Nodal angle: %{theta:.1f}°<br>RONI: %{r:.2f} °C<extra></extra>",
                )
            )
            fig_clock.update_layout(
                polar=dict(radialaxis=dict(title="RONI (°C)", range=[-2.5, 2.5])),
                height=380,
                title="Monthly RONI Around 18.613-Year Nodal Phase (1981–2026)",
            )
            st.plotly_chart(fig_clock, use_container_width=True)
        else:
            render_unavailable("Monthly lunar phase clock", "`lunar_nodal_year` or `roni` missing in `monthly_master.parquet`.")

    with col_right:
        st.subheader("Major Lunar Standstills (PyEphem 4.2.1)")
        if standstills is not None and not standstills.empty:
            fig_st = go.Figure(
                go.Scatter(
                    x=standstills["standstill_year"],
                    y=standstills["max_abs_declination_deg"],
                    mode="lines+markers+text",
                    text=standstills["standstill_year"].astype(int).astype(str),
                    textposition="top center",
                    line=dict(color="#34495e"),
                )
            )
            fig_st.update_layout(
                xaxis_title="Calendar year",
                yaxis_title="Max |geocentric declination| (deg)",
                height=380,
            )
            st.plotly_chart(fig_st, use_container_width=True)
        else:
            render_unavailable("Standstill table (`T-LUN-06`)", "Major standstill table is missing.")


if __name__ == "__main__":
    render()
