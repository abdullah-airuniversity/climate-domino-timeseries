"""Phase 9: leakage-safe rolling-origin forecasts for Pakistan food inflation."""
from __future__ import annotations
import hashlib, json, warnings
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg", force=True)
import matplotlib.pyplot as plt
from scipy.stats import norm
from statsmodels.stats.multitest import multipletests
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.stats.stattools import durbin_watson
from climate_domino.evaluation.forecasting import rolling_origins, metric_row
from climate_domino.reporting.registry import register_result

INPUTS=("data/processed/monthly_master.parquet", "configs/analysis.yaml")
OUTPUTS=("results/tables/T-FCST-01.csv", "results/tables/T-FCST-02.csv", "results/tables/T-FCST-03.csv", "results/tables/T-FCST-04.csv", "results/tables/T-FCST-05.csv", "results/figures/F-FCST-01.png", "results/figures/F-FCST-02.png", "results/registry.json")

def _bh(p):
    p=np.asarray(p,dtype=float); return multipletests(p,method="fdr_bh")[1].tolist() if len(p) else []

def _fingerprint(settings):
    h=hashlib.sha256(json.dumps(settings.analysis["phase9"],sort_keys=True).encode())
    for rel in (*INPUTS,"pipelines/s09_forecasting.py","src/climate_domino/evaluation/forecasting.py"):
        path=settings.root/rel
        if not path.is_file(): raise FileNotFoundError(f"Phase 9 input missing: {path}")
        h.update(path.read_bytes())
    return h.hexdigest()

def run(settings):
    cfg=settings.analysis["phase9"]; root=settings.root
    df=pd.read_parquet(root/INPUTS[0]); df["date"]=pd.to_datetime(df["date"]); df=df.set_index("date").sort_index()
    if df.index.has_duplicates or not df.index.is_monotonic_increasing: raise ValueError("Monthly master dates must be unique and ordered")
    ycol=cfg["target"]; climate=list(cfg["climate_predictors"]); controls=list(cfg["control_predictors"]); base_cols=[ycol]+climate+controls+[cfg["shock_spi_column"],cfg["flood_column"]]
    missing=set(base_cols)-set(df.columns)
    if missing: raise ValueError(f"Forecast inputs missing columns: {sorted(missing)}")
    # Lag every predictor once; at an origin, only the already observed lagged row is carried forward.
    xcols=climate+controls; X=df[xcols].shift(1); block=pd.concat([df[[ycol,cfg["shock_spi_column"],cfg["flood_column"]]],X.add_prefix("x_")],axis=1).dropna(subset=[ycol]+["x_"+c for c in xcols])
    dates=block.index
    expected_dates=pd.date_range(dates[0],dates[-1],freq="MS")
    if not expected_dates.equals(dates): raise ValueError("Common forecast sample has gaps; monthly horizons cannot be indexed positionally")
    y=block[ycol].astype(float).to_numpy(); X=block[["x_"+c for c in xcols]].astype(float)
    initial=int(cfg["initial_train_months"]); hs=list(map(int,cfg["horizons"])); H=max(hs); origins=rolling_origins(len(block),initial,H)
    rows=[]; failures=[]; model_names=["naive","seasonal_naive","sarima","sarimax_controls","sarimax_climate_controls"]
    order=tuple(cfg["sarima_order"]); seasonal=tuple(cfg["sarima_seasonal_order"]); alpha=float(cfg["interval_alpha"]); maxiter=int(cfg["maxiter"]); z=float(norm.ppf(1-alpha/2))
    for oi in origins:
      train_y=pd.Series(y[:oi+1],index=dates[:oi+1]); future_dates=dates[oi+1:oi+H+1]; truth=y[oi+1:oi+H+1]
      if len(truth)!=H: raise ValueError("Incomplete forecast horizon at origin")
      for h in hs:
        target_date=future_dates[h-1]; actual=float(truth[h-1]); target_row=block.loc[target_date]
        shock=bool((pd.notna(target_row[cfg["shock_spi_column"]]) and target_row[cfg["shock_spi_column"]]<=float(cfg["shock_spi_threshold"])) or (pd.notna(target_row[cfg["flood_column"]]) and target_row[cfg["flood_column"]]>0))
        for name in model_names[:2]:
          if name=="naive":
            pred=float(train_y.iloc[-1]); resid=train_y.diff().dropna().to_numpy()
          else:
            pred=float(train_y.iloc[h-13]); resid=(train_y-train_y.shift(12)).dropna().to_numpy()
          qlo,qhi=np.quantile(resid,[alpha/2,1-alpha/2]) if len(resid) else (-1.0,1.0)
          rows.append(dict(origin=dates[oi],train_end=dates[oi],target_date=target_date,horizon=h,model=name,actual=actual,prediction=pred,lower=pred+qlo,upper=pred+qhi,shock=shock,exog_max_date=dates[oi-1]))
      for name, cols in [("sarima",[]),("sarimax_controls",controls),("sarimax_climate_controls",xcols)]:
        try:
          if cols:
            tr=X.iloc[:oi+1][["x_"+c for c in cols]]; mu=tr.mean(); sd=tr.std(ddof=0).replace(0,1).fillna(1); tr=(tr-mu)/sd
            # Forecast future exogenous values are the latest observed, one-month-lagged values at the origin.
            xf=pd.DataFrame(np.repeat(X.iloc[[oi]][["x_"+c for c in cols]].to_numpy(),H,axis=0),index=future_dates,columns=["x_"+c for c in cols]); xf=(xf-mu)/sd
          else: tr=None; xf=None
          with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fit=SARIMAX(train_y,exog=tr,order=order,seasonal_order=seasonal,enforce_stationarity=False,enforce_invertibility=False).fit(disp=False,maxiter=maxiter)
          fc=fit.get_forecast(steps=H,exog=xf); mean=fc.predicted_mean; ci=fc.conf_int(alpha=alpha)
          for h in hs:
            rows.append(dict(origin=dates[oi],train_end=dates[oi],target_date=future_dates[h-1],horizon=h,model=name,actual=float(truth[h-1]),prediction=float(mean.iloc[h-1]),lower=float(ci.iloc[h-1,0]),upper=float(ci.iloc[h-1,1]),shock=bool((pd.notna(block.loc[future_dates[h-1],cfg["shock_spi_column"]]) and block.loc[future_dates[h-1],cfg["shock_spi_column"]]<=float(cfg["shock_spi_threshold"])) or (pd.notna(block.loc[future_dates[h-1],cfg["flood_column"]]) and block.loc[future_dates[h-1],cfg["flood_column"]]>0)),exog_max_date=dates[oi-1]))
        except Exception as exc: failures.append({"origin":str(dates[oi]),"model":name,"error":f"{type(exc).__name__}: {exc}"})
    forecasts=pd.DataFrame(rows)
    if failures: raise RuntimeError(f"Forecast fit failures ({len(failures)}); first: {failures[0]}")
    results=root/"results"; tables=results/"tables"; figs=results/"figures"; tables.mkdir(parents=True,exist_ok=True); figs.mkdir(parents=True,exist_ok=True)
    # Full forecast archive and per-horizon/model metrics.
    forecasts.to_csv(tables/"T-FCST-01.csv",index=False)
    metric=[]
    for (h,m),g in forecasts.groupby(["horizon","model"],sort=True): metric.append({"horizon":int(h),"model":m,**metric_row(g.actual.to_numpy(),g.prediction.to_numpy(),g.lower.to_numpy(),g.upper.to_numpy())})
    met=pd.DataFrame(metric); met.to_csv(tables/"T-FCST-02.csv",index=False)
    dm=[]
    for h in hs:
      sub=forecasts[forecasts.horizon==h].pivot(index="origin",columns="model",values="actual")
      pvt=forecasts[forecasts.horizon==h].pivot(index="origin",columns="model",values="prediction")
      for challenger, baseline, family in [
          ("sarimax_climate_controls", "seasonal_naive", "primary_vs_seasonal_naive"),
          ("sarimax_climate_controls", "sarima", "secondary_vs_univariate_sarima"),
          ("sarimax_climate_controls", "sarimax_controls", "exploratory_climate_increment_vs_controls_only"),
      ]:
        d=np.abs(sub[baseline]-pvt[baseline])-np.abs(sub[challenger]-pvt[challenger]); n=len(d); nw=max(0,min(int(cfg["dm_hac_lags"]),max(int(h)-1,0),n-1))
        from statsmodels.regression.linear_model import OLS
        import statsmodels.api as sm
        fit=OLS(d.to_numpy(),np.ones((n,1))).fit(cov_type="HAC",cov_kwds={"maxlags":nw})
        mean=float(d.mean()); se=float(fit.bse[0]); pval=float(fit.pvalues[0]); dm.append({"horizon":h,"comparison":f"{challenger}_vs_{baseline}","n":n,"mean_abs_loss_improvement_pp":mean,"ci95_low":mean-1.96*se,"ci95_high":mean+1.96*se,"hac_lags":nw,"p_value":pval,"family":family})
    dmt=pd.DataFrame(dm)
    dmt["p_fdr_bh"]=np.nan
    for fam,idx in dmt.groupby("family").groups.items(): dmt.loc[idx,"p_fdr_bh"]=_bh(dmt.loc[idx,"p_value"].tolist())
    dmt.to_csv(tables/"T-FCST-03.csv",index=False)
    # Conditional scores; labels use realized test-period drought/flood conditions only for stratification.
    cond=[]
    for (h,m,shock),g in forecasts.groupby(["horizon","model","shock"]): cond.append({"horizon":int(h),"model":m,"regime":"shock" if shock else "normal",**metric_row(g.actual.to_numpy(),g.prediction.to_numpy(),g.lower.to_numpy(),g.upper.to_numpy())})
    pd.DataFrame(cond).to_csv(tables/"T-FCST-05.csv",index=False)
    spec={"target":ycol,"first_target":str(df[ycol].first_valid_index()),"last_target":str(df[ycol].last_valid_index()),"common_sample_start":str(dates[0]),"common_sample_end":str(dates[-1]),"n_common":len(block),"initial_training_months":initial,"n_origins":len(origins),"origin_start":str(dates[origins[0]]),"origin_end":str(dates[origins[-1]]),"horizons":hs,"models":model_names,"sarima_order":order,"seasonal_order":seasonal,"future_exog":"one-month-lagged predictors held at latest available value at origin; no realized future exog","climate_columns":climate,"control_columns":controls,"climate_ablation":"post-hoc exploratory matched-origin comparison of climate-plus-controls SARIMAX against controls-only SARIMAX; same model order, transforms, sample and persistent exogenous path; four-horizon BH correction","var_excluded":"Phase 6 diagnostics rejected residual whiteness and normality","fit_failures":len(failures),"rolling_origin_rule":"expanding monthly window, common origins; target outcomes after train_end", "dm_hac_rule":"Newey-West HAC maxlags=min(configured cap, horizon-1, n-1)","shock_rule":f"test target month SPI-3 <= {cfg['shock_spi_threshold']} or configured flood dummy positive"}
    (tables/"T-FCST-04.json").write_text(json.dumps(spec,indent=2),encoding="utf-8")
    # Figure 1: MAE by horizon.
    fig,ax=plt.subplots(figsize=(9,5));
    for m,g in met.groupby("model"): ax.plot(g.horizon,g.mae,marker="o",label=m)
    ax.set(title="Pakistan food inflation forecast error by horizon",xlabel="Forecast horizon (months)",ylabel="MAE (percentage points, YoY)"); ax.legend(fontsize=8); fig.text(.01,.01,"Source: project monthly master (World Bank/PBS CPI; NOAA CPC; GPCC; SBP; World Bank commodities). Takeaway: compare climate models with the baseline; scores are out-of-sample, expanding-window.",fontsize=7); fig.tight_layout(rect=(0,.06,1,1)); fig.savefig(figs/"F-FCST-01.png",dpi=int(cfg["figure_dpi"])); plt.close(fig)
    # Figure 2: latest forecast origin paths (model intervals) against observed values.
    last_origin=max(pd.to_datetime(forecasts.origin)); view=forecasts[(forecasts.origin==last_origin)&(forecasts.horizon==forecasts.horizon.max())].sort_values("horizon"); fig,ax=plt.subplots(figsize=(9,5));
    for m,g in forecasts[forecasts.origin==last_origin].groupby("model"):
      g=g.sort_values("horizon"); ax.plot(g.target_date,g.prediction,marker="o",label=m); ax.fill_between(g.target_date,g.lower,g.upper,alpha=.12)
    obs=df.loc[:last_origin,ycol].tail(18); ax.plot(obs.index,obs.values,color="black",label="observed history"); ax.set(title=f"Forecast paths from origin {last_origin:%Y-%m}",xlabel="Month",ylabel="Food CPI inflation (% YoY)"); ax.legend(fontsize=8); fig.autofmt_xdate(); fig.text(.01,.01,"Source: project monthly master. Takeaway: intervals and forecasts use information available at the forecast origin; exogenous paths use persistence.",fontsize=7); fig.tight_layout(rect=(0,.06,1,1)); fig.savefig(figs/"F-FCST-02.png",dpi=int(cfg["figure_dpi"])); plt.close(fig)
    # additional provenance table includes exact coverage and tests run.
    cov=pd.DataFrame([{"series":c,"first_valid":str(df[c].first_valid_index()),"last_valid":str(df[c].last_valid_index()),"nonmissing":int(df[c].notna().sum()),"missing_pct":float(df[c].isna().mean()*100)} for c in [ycol]+xcols+[cfg["shock_spi_column"],cfg["flood_column"]]]); cov.to_csv(tables/"T-FCST-04.csv",index=False)
    regpath=results/"registry.json"; reg=json.loads(regpath.read_text(encoding="utf-8")) if regpath.exists() else {"schema_version":1,"stage_fingerprints":{},"results":{}}
    start,end=str(dates[0].date()),str(dates[-1].date()); n=len(forecasts)
    records=[("T-FCST-01","table",tables/"T-FCST-01.csv",n), ("T-FCST-02","table",tables/"T-FCST-02.csv",len(met)),("T-FCST-03","table",tables/"T-FCST-03.csv",len(dmt)),("T-FCST-04","table",tables/"T-FCST-04.csv",len(cov)),("T-FCST-05","table",tables/"T-FCST-05.csv",len(cond)),("F-FCST-01","figure",figs/"F-FCST-01.png",None),("F-FCST-02","figure",figs/"F-FCST-02.png",None)]
    reg.setdefault("results", {})
    for rid, *_ in records: reg["results"].pop(rid, None)
    for rid,kind,path,nval in records: reg["results"][rid]=register_result(rid,kind,path.relative_to(root),"s09_forecasting",{"config":"analysis.yaml:phase9","source_sha256":hashlib.sha256((root/INPUTS[0]).read_bytes()).hexdigest()},nval,(start,end))
    reg.setdefault("stage_fingerprints", {})["s09_forecasting"]=_fingerprint(settings)
    regpath.write_text(json.dumps(reg,indent=2),encoding="utf-8")

def check(settings)->bool:
    root=settings.root; cfg=settings.analysis.get("phase9")
    if not cfg: return False
    regpath=root/"results/registry.json"
    if not regpath.is_file(): return False
    reg=json.loads(regpath.read_text(encoding="utf-8"))
    if reg.get("stage_fingerprints",{}).get("s09_forecasting")!=_fingerprint(settings): return False
    if not all(x in reg.get("results",{}) for x in ["T-FCST-01","T-FCST-02","T-FCST-03","T-FCST-04","T-FCST-05","F-FCST-01","F-FCST-02"]): return False
    paths=[root/p for p in OUTPUTS]
    if not all(p.is_file() for p in paths): return False
    f=pd.read_csv(root/"results/tables/T-FCST-01.csv",parse_dates=["origin","train_end","target_date","exog_max_date"]); hs=list(cfg["horizons"]); models={"naive","seasonal_naive","sarima","sarimax_controls","sarimax_climate_controls"}
    if f.empty or set(f.model)!=models or set(f.horizon)!=set(hs): return False
    if not (f.train_end.eq(f.origin)).all() or not (f.exog_max_date.eq(f.origin-pd.DateOffset(months=1))).all() or not (f.target_date>f.train_end).all(): return False
    keys=f.groupby(["horizon","model"]).size()
    if keys.nunique()!=1 or keys.iloc[0]<int(cfg["min_origins"]): return False
    if not (f.lower<=f.prediction).all() or not (f.prediction<=f.upper).all(): return False
    d=pd.read_csv(root/"results/tables/T-FCST-03.csv"); return len(d[d.family=="primary_vs_seasonal_naive"])==len(hs) and len(d[d.family=="secondary_vs_univariate_sarima"])==len(hs) and len(d[d.family=="exploratory_climate_increment_vs_controls_only"])==len(hs) and d.p_fdr_bh.notna().all()
