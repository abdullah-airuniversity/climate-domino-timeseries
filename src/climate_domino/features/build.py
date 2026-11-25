"""Phase 2 feature engineering: SPI, anomalies, ENSO regimes, lunar phase, crop & price features."""
from __future__ import annotations

import math
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd
import yaml

from climate_domino.config import Settings

_NORM = NormalDist()
LUNAR_NODAL_PERIOD_YEARS = 18.613
LUNAR_EPOCH_YEAR = 2006.5  # June 2006 major lunar standstill reference


def _gammainc_lower_reg(a: float, x: float) -> float:
    """Regularized lower incomplete gamma P(a, x) = gamma(a, x) / Gamma(a)."""
    if x <= 0.0:
        return 0.0
    if a <= 0.0:
        return 1.0
    ln_gamma_a = math.lgamma(a)
    if x < a + 1.0:
        ap = a
        summ = 1.0 / a
        delta = summ
        for _ in range(200):
            ap += 1.0
            delta *= x / ap
            summ += delta
            if abs(delta) < abs(summ) * 1e-12:
                break
        return min(1.0, max(0.0, summ * math.exp(-x + a * math.log(x) - ln_gamma_a)))
    # Continued fraction for Q(a, x) = 1 - P(a, x)
    b = x + 1.0 - a
    c = 1.0 / 1e-30
    d = 1.0 / b
    h = d
    for i in range(1, 200):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < 1e-30:
            d = 1e-30
        c = b + an / c
        if abs(c) < 1e-30:
            c = 1e-30
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-12:
            break
    q = math.exp(-x + a * math.log(x) - ln_gamma_a) * h
    return min(1.0, max(0.0, 1.0 - q))


def _fit_thom_gamma(positives: np.ndarray) -> tuple[float, float] | None:
    """Fit Gamma(alpha, beta) by Thom's MLE on strictly positive precipitation values."""
    if positives.size < 5:
        return None
    mean_x = float(np.mean(positives))
    if mean_x <= 0.0:
        return None
    a_stat = math.log(mean_x) - float(np.mean(np.log(positives)))
    if a_stat <= 1e-9:
        return None
    alpha = (1.0 + math.sqrt(1.0 + 4.0 * a_stat / 3.0)) / (4.0 * a_stat)
    beta = mean_x / alpha
    return alpha, beta


def compute_spi_series(
    precip: pd.Series,
    dates: pd.Series,
    scale: int,
    base_years: tuple[int, int],
) -> pd.Series:
    """Compute WMO-GWP Gamma SPI at `scale` months using `base_years` climatology."""
    rolling = precip.rolling(window=scale, min_periods=scale).sum()
    years = pd.to_datetime(dates).dt.year
    months = pd.to_datetime(dates).dt.month
    in_base = (years >= base_years[0]) & (years <= base_years[1]) & rolling.notna()

    out = pd.Series(np.nan, index=precip.index, dtype=float)
    for m in range(1, 13):
        base_vals = rolling[in_base & (months == m)].to_numpy(dtype=float)
        if base_vals.size < 10:
            continue
        q_zero = float(np.mean(base_vals <= 0.0))
        params = _fit_thom_gamma(base_vals[base_vals > 0.0])
        target_idx = rolling.index[(months == m) & rolling.notna()]
        for idx in target_idx:
            val = float(rolling.loc[idx])
            if val <= 0.0:
                cdf = q_zero if q_zero > 0.0 else 1e-4
            elif params is None:
                continue
            else:
                alpha, beta = params
                cdf = q_zero + (1.0 - q_zero) * _gammainc_lower_reg(alpha, val / beta)
            cdf = min(1.0 - 1e-4, max(1e-4, cdf))
            out.loc[idx] = _NORM.inv_cdf(cdf)
    return out


def build_rainfall_features(
    gpcc_df: pd.DataFrame,
    base_years: tuple[int, int],
    spi_scales: list[int],
) -> pd.DataFrame:
    """Compute regional rainfall anomalies (1981-2010 base) and SPI-1/3/6/12."""
    df = gpcc_df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["region", "date"]).reset_index(drop=True)
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month

    chunks: list[pd.DataFrame] = []
    for _, grp in df.groupby("region", sort=False):
        grp = grp.copy()
        in_base = (grp["year"] >= base_years[0]) & (grp["year"] <= base_years[1])
        clim = grp.loc[in_base].groupby("month")["rainfall_mm"].mean()
        clim_infill = grp.loc[in_base].groupby("month")["rainfall_infill_mm"].mean()
        grp["rain_clim_mm"] = grp["month"].map(clim)
        grp["rain_anom_mm"] = grp["rainfall_mm"] - grp["rain_clim_mm"]
        grp["rain_anom_pct"] = np.where(
            grp["rain_clim_mm"] > 0.0,
            100.0 * grp["rain_anom_mm"] / grp["rain_clim_mm"],
            np.nan,
        )
        grp["rain_infill_anom_mm"] = grp["rainfall_infill_mm"] - grp["month"].map(clim_infill)
        for scale in spi_scales:
            grp[f"spi_{scale}"] = compute_spi_series(grp["rainfall_mm"], grp["date"], scale, base_years)
        chunks.append(grp)

    out = pd.concat(chunks, ignore_index=True).sort_values(["date", "region"]).reset_index(drop=True)
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    return out.drop(columns=["year", "month"])


def _classify_enso_regime(roni: pd.Series, threshold: float, min_run: int) -> pd.Series:
    """Classify El Nino / La Nina episodes requiring >= `min_run` consecutive months."""
    phase = pd.Series("Neutral", index=roni.index, dtype=object)
    for label, cond in (("El_Nino", roni >= threshold), ("La_Nina", roni <= -threshold)):
        run_id = (cond != cond.shift(1)).cumsum()
        counts = cond.groupby(run_id).transform("sum")
        phase.loc[cond & (counts >= min_run)] = label
    return phase


def build_enso_and_lunar_features(
    enso_df: pd.DataFrame,
    threshold: float,
    min_run: int,
) -> pd.DataFrame:
    """Add ENSO phase flags, 3-month tendency, and deterministic 18.613-yr lunar nodal phase."""
    df = enso_df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    df["enso_phase"] = _classify_enso_regime(df["roni"], threshold, min_run)
    df["roni_3m_change"] = df["roni"] - df["roni"].shift(3)
    decimal_year = df["date"].dt.year + (df["date"].dt.month - 0.5) / 12.0
    nodal_year = (decimal_year - LUNAR_EPOCH_YEAR) % LUNAR_NODAL_PERIOD_YEARS
    angle = 2.0 * math.pi * nodal_year / LUNAR_NODAL_PERIOD_YEARS
    df["lunar_nodal_year"] = nodal_year
    df["lunar_sin"] = np.sin(angle)
    df["lunar_cos"] = np.cos(angle)
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    return df


def build_crop_features(crops_df: pd.DataFrame) -> pd.DataFrame:
    """Compute causal 5-year trailing yield anomalies (%) for Pakistan and World."""
    yields = crops_df[crops_df["element"] == "Yield"].copy()
    yields = yields.sort_values(["area", "crop", "year"]).reset_index(drop=True)
    chunks: list[pd.DataFrame] = []
    for _, grp in yields.groupby(["area", "crop"], sort=False):
        grp = grp.copy()
        baseline = grp["value"].shift(1).rolling(window=5, min_periods=3).mean()
        grp["yield_baseline_5y"] = baseline
        grp["yield_anom_pct"] = 100.0 * (grp["value"] - baseline) / baseline
        chunks.append(grp)
    return pd.concat(chunks, ignore_index=True).sort_values(["area", "crop", "year"]).reset_index(drop=True)


def build_macro_and_commodity_features(
    macro_df: pd.DataFrame,
    comm_df: pd.DataFrame,
    base_years: tuple[int, int],
) -> pd.DataFrame:
    """Compute MoM log-returns, YoY changes, and seasonally adjusted food CPI MoM."""
    m = macro_df.copy()
    m["date"] = pd.to_datetime(m["date"])
    c = comm_df.copy()
    c["date"] = pd.to_datetime(c["date"])
    df = m.merge(c, on="date", how="outer").sort_values("date").reset_index(drop=True)

    df["food_cpi_mom_pct"] = 100.0 * np.log(df["food_cpi_index"] / df["food_cpi_index"].shift(1))
    df["pkr_per_usd_mom_pct"] = 100.0 * np.log(df["pkr_per_usd"] / df["pkr_per_usd"].shift(1))
    df["pkr_per_usd_yoy_pct"] = df["pkr_per_usd"].pct_change(12, fill_method=None) * 100.0

    for col in ("wheat_usd_mt", "rice_usd_mt", "maize_usd_mt", "soybeans_usd_mt", "sugar_usd_kg", "brent_oil_usd_bbl"):
        stem = col.split("_usd_")[0]
        df[f"{stem}_mom_pct"] = 100.0 * np.log(df[col] / df[col].shift(1))
        df[f"{stem}_yoy_pct"] = df[col].pct_change(12, fill_method=None) * 100.0

    # Seasonal adjustment of food CPI MoM using expanding causal calendar-month mean (min 3 obs)
    df["month"] = df["date"].dt.month
    seasonal = (
        df.groupby("month")["food_cpi_mom_pct"]
        .transform(lambda s: s.shift(1).expanding(min_periods=3).mean())
    )
    df["food_cpi_sa_mom_pct"] = df["food_cpi_mom_pct"] - seasonal
    df = df.drop(columns=["month"])
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    return df


def run_features(settings: Settings) -> dict[str, Path]:
    """Build processed feature tables from data/interim/ into data/processed/."""
    interim = settings.path("interim")
    processed = settings.path("processed")
    processed.mkdir(parents=True, exist_ok=True)
    analysis_cfg = yaml.safe_load((settings.root / "configs/analysis.yaml").read_text(encoding="utf-8"))

    gpcc_df = pd.read_csv(interim / "gpcc_pakistan_monthly.csv")
    enso_df = pd.read_csv(interim / "enso_monthly.csv")
    comm_df = pd.read_csv(interim / "worldbank_commodities_monthly.csv")
    macro_df = pd.read_csv(interim / "pakistan_macro_monthly.csv")
    crops_df = pd.read_csv(interim / "crops_annual.csv")
    flood_df = pd.read_csv(interim / "pakistan_floods_events.csv")

    rain_feat = build_rainfall_features(
        gpcc_df, settings.climatology_base, [int(s) for s in analysis_cfg["spi_scales"]]
    )
    enso_feat = build_enso_and_lunar_features(
        enso_df,
        float(analysis_cfg["enso_threshold"]),
        int(analysis_cfg["enso_min_overlapping_seasons"]),
    )
    crop_feat = build_crop_features(crops_df)
    macro_feat = build_macro_and_commodity_features(macro_df, comm_df, settings.climatology_base)

    # Master Pakistan monthly panel (1981-01 onward where rainfall begins through 2026-10)
    pak_rain = rain_feat[rain_feat["region"] == "Pakistan"].drop(columns=["region", "unit", "frequency"])
    # Also pivot provincial rainfall_mm and spi_3 so monthly_master.parquet has full regional detail
    prov_rain = rain_feat[rain_feat["region"] != "Pakistan"].pivot(
        index="date", columns="region", values=["rainfall_mm", "spi_3"]
    )
    prov_rain.columns = [
        f"{'rain_mm' if metric == 'rainfall_mm' else 'spi_3'}_{reg.lower()}"
        for metric, reg in prov_rain.columns
    ]
    prov_rain = prov_rain.reset_index()

    flood_monthly = flood_df[["date", "flood_dummy"]].copy()
    monthly_master = (
        macro_feat.merge(enso_feat, on="date", how="outer")
        .merge(pak_rain, on="date", how="left")
        .merge(prov_rain, on="date", how="left")
        .merge(flood_monthly, on="date", how="left")
    )
    monthly_master["date"] = pd.to_datetime(monthly_master["date"])
    monthly_master = (
        monthly_master[monthly_master["date"] >= pd.Timestamp("1981-01-01")]
        .sort_values("date")
        .reset_index(drop=True)
    )

    # Annual master table: crop yields/anomalies joined with annual flood & climate summaries
    rain_ann = rain_feat[rain_feat["region"] == "Pakistan"].copy()
    rain_ann["year"] = pd.to_datetime(rain_ann["date"]).dt.year
    rain_ann_summary = (
        rain_ann.groupby("year", as_index=False)
        .agg(pakistan_annual_rain_mm=("rainfall_mm", "sum"), pakistan_mean_spi_12=("spi_12", "mean"))
    )
    enso_ann = enso_feat.copy()
    enso_ann["year"] = pd.to_datetime(enso_ann["date"]).dt.year
    enso_ann_summary = enso_ann.groupby("year", as_index=False).agg(annual_mean_roni=("roni", "mean"))

    annual_master = (
        crop_feat.merge(flood_df[["year", "flood_dummy", "event_name"]], on="year", how="left")
        .merge(rain_ann_summary, on="year", how="left")
        .merge(enso_ann_summary, on="year", how="left")
        .sort_values(["area", "crop", "year"])
        .reset_index(drop=True)
    )

    rain_feat_pq = rain_feat.copy()
    rain_feat_pq["date"] = pd.to_datetime(rain_feat_pq["date"])

    outputs = {
        "monthly_master": (processed / "monthly_master.parquet", monthly_master),
        "annual_master": (processed / "annual_master.parquet", annual_master),
        "pakistan_rainfall_spi_monthly": (processed / "pakistan_rainfall_spi_monthly.parquet", rain_feat_pq),
    }
    written: dict[str, Path] = {}
    for key, (path, df) in outputs.items():
        df.to_parquet(path, index=False, engine="pyarrow")
        written[key] = path
    return written
