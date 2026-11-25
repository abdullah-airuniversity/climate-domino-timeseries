"""Pure matplotlib figure builders for Phase 4 EDA."""
from __future__ import annotations
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

def _footer(fig: plt.Figure, source: str, takeaway: str) -> None:
    fig.subplots_adjust(bottom=0.23)
    fig.text(0.01, 0.105, f"Source: {source}", ha="left", va="bottom", fontsize=8, wrap=True)
    fig.text(0.01, 0.035, f"Takeaway: {takeaway}", ha="left", va="bottom", fontsize=8, wrap=True)

def _new_fig():
    return plt.subplots(figsize=(11, 6))

def plot_enso(monthly, threshold, source):
    frame=monthly.dropna(subset=["roni"]).copy(); frame["date"]=pd.to_datetime(frame["date"])
    fig,ax=_new_fig(); ax.plot(frame.date,frame.roni,color="#303f9f",lw=1.0)
    ax.fill_between(frame.date,frame.roni,0,where=frame.roni>=0,color="#d95f02",alpha=.28,interpolate=True)
    ax.fill_between(frame.date,frame.roni,0,where=frame.roni<0,color="#1b9e77",alpha=.28,interpolate=True)
    ax.axhline(0,color="black",lw=.7); ax.axhline(threshold,color="gray",ls="--",lw=.8); ax.axhline(-threshold,color="gray",ls="--",lw=.8)
    ax.set(title="Monthly Relative Oceanic Niño Index",xlabel="Month",ylabel="RONI (°C anomaly)")
    ax.xaxis.set_major_locator(mdates.YearLocator(5)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y")); ax.grid(alpha=.2)
    takeaway=f"RONI spans {frame.date.min():%Y-%m} to {frame.date.max():%Y-%m}; shading distinguishes positive and negative monthly departures."
    _footer(fig,source,takeaway); return fig,takeaway

def plot_rainfall_profile(profile, region_order, source):
    fig,ax=_new_fig(); month_labels=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
    for region in region_order:
        part=profile[profile.region==region].sort_values("calendar_month")
        if not part.empty: ax.plot(part.calendar_month,part.mean_rainfall_mm,marker="o",ms=3,label=region)
    ax.set_xticks(range(1,13),month_labels); ax.set(title="Regional Mean Rainfall by Calendar Month",xlabel="Calendar month",ylabel="Mean rainfall (mm/month)")
    ax.grid(alpha=.2); ax.legend(ncol=2,fontsize=8)
    pak=profile[profile.region=="Pakistan"].sort_values("mean_rainfall_mm")
    peak=month_labels[int(pak.iloc[-1].calendar_month)-1] if not pak.empty else "unknown"
    takeaway=f"In the GPCC sample, Pakistan's highest calendar-month mean rainfall is in {peak}."
    _footer(fig,source,takeaway); return fig,takeaway

def plot_spi_heatmap(rainfall, region_order, drought_threshold, display_range, tick_months, source):
    wide=rainfall.pivot(index="region",columns="date",values="spi_3").reindex(region_order)
    dates=pd.to_datetime(wide.columns); values=wide.to_numpy(dtype=float)
    fig,ax=plt.subplots(figsize=(13,5.7)); mesh=ax.imshow(values,aspect="auto",interpolation="nearest",cmap="RdYlBu",vmin=-display_range,vmax=display_range)
    ax.set_yticks(range(len(wide.index)),wide.index); tick_idx=np.arange(0,len(dates),tick_months); ax.set_xticks(tick_idx,[dates[i].strftime("%Y") for i in tick_idx])
    ax.set(title="Regional Pakistan SPI-3 Timeline",xlabel="Year",ylabel="Region")
    cb=fig.colorbar(mesh,ax=ax,pad=.02); cb.set_label("SPI-3 (standard deviations)")
    pak=rainfall[rainfall.region=="Pakistan"]; drought=int((pak.spi_3<=drought_threshold).sum())
    takeaway=f"The national SPI-3 series contains {drought} observed months at or below {drought_threshold:g}; colors show regional timing."
    _footer(fig,source,takeaway); return fig,takeaway

def plot_seasonal_composites(composites, source):
    subset=composites[composites.region=="Pakistan"]; phases=["La_Nina","Neutral","El_Nino"]; seasons=list(subset.season.drop_duplicates())
    fig,ax=_new_fig(); width=.34; x=np.arange(len(phases))
    for i,season in enumerate(seasons):
        part=subset[subset.season==season].set_index("preceding_enso_phase")
        means=[part.loc[p,"mean_rain_anomaly_total_mm"] if p in part.index else np.nan for p in phases]
        ns=[int(part.loc[p,"n_seasons"]) if p in part.index else 0 for p in phases]
        bars=ax.bar(x+(i-(len(seasons)-1)/2)*width,means,width,label=season)
        for bar,n in zip(bars,ns):
            if n: ax.annotate(f"n={n}",(bar.get_x()+bar.get_width()/2,bar.get_height()),xytext=(0,4),textcoords="offset points",ha="center",fontsize=7)
    ax.axhline(0,color="black",lw=.7); ax.set_xticks(x,phases)
    ax.set(title="Pakistan Seasonal Rainfall-Anomaly Composites",xlabel="Preceding-season RONI category",ylabel="Mean seasonal anomaly total (mm)")
    ax.legend(title="Rainfall season"); ax.grid(axis="y",alpha=.2)
    valid=subset.dropna(subset=["mean_rain_anomaly_total_mm"])
    best=valid.loc[valid.mean_rain_anomaly_total_mm.abs().idxmax()] if not valid.empty else None
    takeaway="Bars are descriptive means with season counts; no significance test is applied." if best is None else f"Largest absolute composite is {best.season}/{best.preceding_enso_phase} ({best.mean_rain_anomaly_total_mm:.1f} mm; n={int(best.n_seasons)} seasons)."
    _footer(fig,source,takeaway); return fig,takeaway

def plot_food_inflation(monthly, flood_event_months, source):
    frame=monthly.dropna(subset=["food_cpi_yoy_pct"]).copy(); frame["date"]=pd.to_datetime(frame.date)
    fig,ax=_new_fig(); ax.plot(frame.date,frame.food_cpi_yoy_pct,color="#b2182b",lw=1.5)
    ax.axhline(0,color="black",lw=.7)
    for event_month in flood_event_months:
        event_date=pd.Period(event_month,freq="M").to_timestamp()
        ax.axvline(event_date,color="black",ls=":",lw=.8,alpha=.8)
    ax.set(title="Pakistan Food CPI Inflation",xlabel="Month",ylabel="Food CPI inflation (% year over year)")
    ax.xaxis.set_major_locator(mdates.YearLocator(2)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y")); ax.grid(alpha=.2)
    takeaway=f"The spliced food-CPI YoY series covers {frame.date.min():%Y-%m}–{frame.date.max():%Y-%m}; source transition is documented in the panel; dotted lines mark 2010, 2022, and 2025 flood years."
    _footer(fig,source,takeaway); return fig,takeaway

def plot_commodity_indices(monthly, variables, base_start, base_end, source):
    frame=monthly.copy(); frame["date"]=pd.to_datetime(frame.date)
    start=pd.Period(base_start,freq="M").to_timestamp(); end=pd.Period(base_end,freq="M").to_timestamp()
    fig,ax=_new_fig(); end_values={}
    for col in variables:
        base=frame.loc[frame.date.between(start,end),col].dropna()
        if base.empty: raise ValueError(f"No {col} values in configured commodity index base period")
        series=100*frame[col]/base.mean(); ax.plot(frame.date,series,label=col.replace("_usd_"," ").replace("_mt",""))
        finite=series.dropna()
        if not finite.empty: end_values[col]=float(finite.iloc[-1])
    base_year = pd.Period(base_start, freq="M").year
    ax.axhline(100,color="black",lw=.7,ls="--")
    ax.set(title=f"World Commodity Prices ({base_year} average = 100)",xlabel="Month",ylabel=f"Price index ({base_year} average = 100)")
    ax.legend(ncol=2,fontsize=8); ax.grid(alpha=.2); ax.xaxis.set_major_locator(mdates.YearLocator(5)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    top=max(end_values,key=end_values.get) if end_values else "unknown"
    takeaway=f"Indices use each commodity's mean price in {base_start}–{base_end}; {top} has the highest latest index among plotted series."
    _footer(fig,source,takeaway); return fig,takeaway

def plot_crop_anomalies(annual, source):
    frame=annual[(annual.area=="Pakistan")&(annual.element=="Yield")].copy(); fig,ax=_new_fig()
    for crop,group in frame.groupby("crop"):
        group=group.sort_values("year"); ax.plot(group.year,group.yield_anom_pct,marker=".",ms=3,lw=.9,label=crop)
    ax.axhline(0,color="black",lw=.7); ax.set(title="Pakistan Crop Yield Anomalies",xlabel="Year",ylabel="Yield departure from prior five-year mean (%)")
    ax.legend(ncol=3,fontsize=8); ax.grid(alpha=.2)
    takeaway=f"Annual crop series span {int(frame.year.min())}–{int(frame.year.max())}; anomalies use the strictly trailing five-year yield baseline."
    _footer(fig,source,takeaway); return fig,takeaway

def plot_correlation(matrix, source):
    vals=matrix.to_numpy(dtype=float); fig,ax=plt.subplots(figsize=(11,8)); image=ax.imshow(vals,cmap="RdBu_r",vmin=-1,vmax=1,aspect="auto")
    labels=list(matrix.columns); ax.set_xticks(range(len(labels)),labels,rotation=55,ha="right"); ax.set_yticks(range(len(labels)),labels)
    ax.set(title="Pairwise Monthly Correlation Map",xlabel="Variable",ylabel="Variable")
    for i in range(len(labels)):
        for j in range(len(labels)):
            if np.isfinite(vals[i,j]): ax.text(j,i,f"{vals[i,j]:.2f}",ha="center",va="center",fontsize=6)
    cb=fig.colorbar(image,ax=ax,pad=.02); cb.set_label("Pearson correlation (unitless)")
    off=vals.copy(); np.fill_diagonal(off,np.nan); idx=np.unravel_index(np.nanargmax(np.abs(off)),off.shape)
    takeaway=f"Largest absolute pairwise correlation is {labels[idx[0]]} vs {labels[idx[1]]} (r={off[idx]:.2f}); this is descriptive, not causal evidence."
    _footer(fig,source,takeaway); return fig,takeaway

def plot_stl(components, series_name, unit, source):
    dates=pd.to_datetime(components.date); fig,axes=plt.subplots(4,1,figsize=(11,8),sharex=True)
    fields=[("observed","Observed"),("trend","Trend"),("seasonal","Seasonal"),("remainder","Remainder")]
    for ax,(field,label) in zip(axes,fields): ax.plot(dates,components[field],lw=.8); ax.set_ylabel(f"{label}\n({unit})"); ax.grid(alpha=.15)
    axes[0].set_title(f"STL Decomposition: {series_name}"); axes[-1].set_xlabel("Month")
    axes[-1].xaxis.set_major_locator(mdates.YearLocator(2)); axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    takeaway=f"STL separates trend, repeating 12-month seasonality, and remainder over {dates.min():%Y-%m}–{dates.max():%Y-%m}; components are descriptive."
    _footer(fig,source,takeaway); return fig,takeaway
