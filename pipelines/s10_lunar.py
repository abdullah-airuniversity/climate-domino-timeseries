"""Phase 10: supplementary lunar nodal-cycle replication and astronomy cross-check."""
from __future__ import annotations
import hashlib, json, textwrap
from pathlib import Path
import matplotlib
matplotlib.use("Agg",force=True)
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests
from climate_domino.data.sources.enso_long import parse_noaa_long_nino34,parse_stahle_soi_proxy
from climate_domino.data.sources.noaa import parse_roni
from climate_domino.features.lunar import assign_yasuda_tide_year,phase_randomized_surrogates,astronomical_lunar_cycles
from climate_domino.reporting.registry import register_result

STAGE="s10_lunar"
CFG_PATH="configs/analysis.yaml"
INPUTS=(CFG_PATH,)
TABLES={
 "T-LUN-01":"lunar_nino34_annual.csv",
 "T-LUN-02":"lunar_nino34_tideyear_composites.csv",
 "T-LUN-03":"lunar_surrogate_tests.csv",
 "T-LUN-04":"lunar_analysis_summary.json",
 "T-LUN-05":"lunar_ascending_nodes.csv",
 "T-LUN-06":"lunar_major_standstills.csv",
 "T-LUN-07":"lunar_roni_composites.csv",
 "T-LUN-08":"lunar_stahle_proxy_annual.csv",
 "T-LUN-09":"lunar_stahle_proxy_composites.csv",
}
FIGURES=("F-LUN-01","F-LUN-02")
OUTPUTS=tuple([f"results/tables/{v}" for v in TABLES.values()]+[f"results/figures/{f}.png" for f in FIGURES]+["results/registry.json"])

def _fingerprint(settings):
 cfg=settings.analysis["phase10"]; h=hashlib.sha256(json.dumps(cfg,sort_keys=True).encode())
 for rel in (*INPUTS,cfg["nino_file"],cfg["soi_proxy_file"],cfg["roni_file"],"pipelines/s10_lunar.py","src/climate_domino/features/lunar.py","src/climate_domino/data/sources/enso_long.py"):
  p=settings.root/rel
  if not p.is_file(): raise FileNotFoundError(f"Phase 10 input missing: {p}")
  with p.open("rb") as f:
   for chunk in iter(lambda:f.read(1<<20),b""): h.update(chunk)
 return h.hexdigest()

def _djf_nino(monthly:pd.Series,djf_months:list[int],anchor_month:int)->pd.Series:
 vals=[]
 years=range(int(monthly.index.min().year),int(monthly.index.max().year)+1)
 for year in years:
  idx=pd.to_datetime([f"{year-(1 if month>anchor_month else 0)}-{month:02d}-01" for month in djf_months]); v=monthly.reindex(idx)
  vals.append((year,float(v.mean()) if v.notna().all() else np.nan))
 return pd.Series(dict(vals),name="nino34_djf_c",dtype=float).sort_index()

def _djf_roni(path:Path,center_month:int)->pd.Series:
 frame=parse_roni(path); jan=frame.loc[(frame.index.month == center_month),"roni"].copy(); jan.index=jan.index.year; jan.index.name="year"; jan.name="roni_djf_c"; return jan

def _surrogate_tests(frame:pd.DataFrame,value_col:str,source:str,el_bins:list[int],la_bins:list[int],n_surrogates:int,seed:int,period_years:float)->tuple[list[dict],pd.DataFrame]:
 d=frame[["year","tide_year",value_col]].dropna().copy(); d["year"]=d.year.astype(int); x=d[value_col].to_numpy(dtype=float); ty=d.tide_year.to_numpy(dtype=int)
 if len(x)<60: raise ValueError(f"Too few annual values for surrogate analysis: {source} n={len(x)}")
 sur=phase_randomized_surrogates(x,n_surrogates,seed); mean=float(x.mean()); rows=[]; composite=[]
 el_idx=np.isin(ty,el_bins); la_idx=np.isin(ty,la_bins); target_idx=el_idx|la_idx; other_idx=~target_idx
 for tide_year in sorted(set(el_bins+la_bins)):
  mask=ty==tide_year; obs=float(x[mask].mean()-mean); null=sur[:,mask].mean(axis=1)-sur.mean(axis=1)
  p=(1+int(np.sum(np.abs(null)>=abs(obs))))/(n_surrogates+1)
  sign=(1 if tide_year in el_bins else -1) if source!="stahle_proxy_preinstrumental" else (-1 if tide_year in el_bins else 1)
  rows.append({"source":source,"sample":"in_sample" if source!="stahle_proxy_preinstrumental" else "preinstrumental_proxy","test":f"tide_year_{tide_year}_mean_minus_overall","tide_year":int(tide_year),"observed_effect":obs,"expected_sign":sign,"p_surrogate":p,"p_tail":"two-sided","n_years":int(mask.sum()),"n_effective_cycles":len(x)/period_years,"n_surrogates":n_surrogates})
  composite.append({"tide_year":int(tide_year),"mean":float(x[mask].mean()),"n":int(mask.sum()),"null_low":float(np.quantile(sur[:,mask].mean(axis=1),.025)),"null_high":float(np.quantile(sur[:,mask].mean(axis=1),.975)),"group":"El Niño target" if sign==1 else "La Niña target"})
 obs_target=float(x[target_idx].mean()-x[other_idx].mean()); null_target=sur[:,target_idx].mean(axis=1)-sur[:,other_idx].mean(axis=1)
 rows.append({"source":source,"sample":"in_sample" if source!="stahle_proxy_preinstrumental" else "preinstrumental_proxy","test":"six_target_bins_minus_remaining_bins","tide_year":None,"observed_effect":obs_target,"expected_sign":0,"p_surrogate":(1+int(np.sum(np.abs(null_target)>=abs(obs_target))))/(n_surrogates+1),"p_tail":"two-sided","n_years":int(target_idx.sum()),"n_effective_cycles":len(x)/period_years,"n_surrogates":n_surrogates})
 # Orient the score so positive always means the registered El Niño/La Niña sign pattern.
 obs_dir=float(x[el_idx].mean()-x[la_idx].mean()) if source!="stahle_proxy_preinstrumental" else float(x[la_idx].mean()-x[el_idx].mean())
 null_dir=(sur[:,el_idx].mean(axis=1)-sur[:,la_idx].mean(axis=1)) if source!="stahle_proxy_preinstrumental" else (sur[:,la_idx].mean(axis=1)-sur[:,el_idx].mean(axis=1))
 rows.append({"source":source,"sample":"in_sample" if source!="stahle_proxy_preinstrumental" else "preinstrumental_proxy","test":"registered_direction_score","tide_year":None,"observed_effect":obs_dir,"expected_sign":1,"p_surrogate":(1+int(np.sum(null_dir>=obs_dir)))/(n_surrogates+1),"p_tail":"one-sided_positive","n_years":int(el_idx.sum()+la_idx.sum()),"n_effective_cycles":len(x)/period_years,"n_surrogates":n_surrogates})
 return rows,pd.DataFrame(composite)

def _phase_table(series:pd.Series,epoch:float,period:float,offset:float,value_name:str,role:dict[int,str])->pd.DataFrame:
 f=series.rename(value_name).rename_axis("year").reset_index(); phases=assign_yasuda_tide_year(f.year.to_numpy(),epoch,period,offset); out=f.merge(phases,on="year",validate="one_to_one"); out["sample_role"]=out.year.map(role).fillna("outside_registered_period"); return out

def _plot_composite(comp:pd.DataFrame,nino_start:int,nino_end:int,source:str,base_period:list[int],takeaway:str):
 fig,ax=plt.subplots(figsize=(10,5)); c=comp.sort_values("tide_year"); colors=c.registered_group.map({"El_Nino":"#c94c4c","La_Nina":"#4477aa"}).fillna("#777777")
 ax.bar(c.tide_year,c["mean_nino34_djf_c"],color=colors,width=.72); ax.vlines(c.tide_year,c.null_95_low_c,c.null_95_high_c,color="black",lw=.9,label="Phase-randomized 95% null band"); ax.legend(frameon=False,fontsize=8)
 ax.axhline(0,color="black",lw=.8); ax.set(title="Historical DJF Niño 3.4 composite by Yasuda tide-year",xlabel="Tide-year after maximum diurnal tide [year 0 at maximum]",ylabel="DJF Niño 3.4 anomaly [°C]"); ax.set_xticks(c.tide_year.astype(int)); ax.set_xlim(float(c.tide_year.min())-.7,float(c.tide_year.max())+.7)
 note=f"Source: {source} (monthly anomaly base {base_period[0]}–{base_period[1]}); sample {nino_start}–{nino_end}. Black verticals show phase-randomized 95% null bands, not confidence intervals. {takeaway}"; fig.text(.01,.012,textwrap.fill(note,width=145),fontsize=7.0,va="bottom"); fig.tight_layout(rect=(0,.13,1,1)); return fig

def _plot_astronomy(standstills:pd.DataFrame,source:str,takeaway:str,expected_years:list[int]):
 fig,ax=plt.subplots(figsize=(10,5.0)); ax.plot(standstills.standstill_year,standstills.max_abs_declination_deg,color="#34495e",marker="o",lw=1.4); ax.set(title="Astronomical lunar major standstills",xlabel="Calendar year",ylabel="Annual maximum absolute geocentric\nlunar declination [degrees]"); ax.grid(alpha=.2)
 for _,r in standstills.iterrows(): ax.annotate(str(int(r.standstill_year)),(r.standstill_year,r.max_abs_declination_deg),xytext=(0,7),textcoords="offset points",ha="center",fontsize=8)
 note=f"Source: {source}; geocentric positions sampled every configured 6 hours. Major peaks are checked against configured reference years and ascending-node longitude cycle. {takeaway}"; fig.text(.01,.012,textwrap.fill(note,width=140),fontsize=7.0,va="bottom"); fig.tight_layout(rect=(0,.13,1,1)); return fig

def run(settings):
 cfg=settings.analysis["phase10"]; root=settings.root; seed=settings.random_seed; el=list(map(int,cfg["el_nino_tide_years"])); la=list(map(int,cfg["la_nina_tide_years"])); target=el+la; reps=int(cfg["surrogate_replications"])
 nino=parse_noaa_long_nino34(root/cfg["nino_file"],float(cfg["nino_missing_sentinel"]))["nino34_c"]
 djf=_djf_nino(nino,list(map(int,cfg["djf_months"])),int(cfg["djf_anchor_year_month"])); nfirst=int(djf.first_valid_index()); nlast=int(djf.last_valid_index())
 if djf.loc[nfirst:nlast].isna().any(): raise ValueError("Long Niño 3.4 contains missing DJF winters; no gap filling is permitted")
 roles={int(y):"in_sample" for y in range(int(cfg["in_sample_start_year"]),int(cfg["in_sample_end_year"])+1)}; roles.update({int(y):"out_of_sample" for y in range(int(cfg["out_of_sample_start_year"]),nlast+1)})
 full=_phase_table(djf,float(cfg["yasuda_epoch_year"]),float(cfg["yasuda_period_years"]),float(cfg["yasuda_djf_offset"]),"nino34_djf_c",roles)
 main=full.loc[full.sample_role.eq("in_sample")].dropna(subset=["nino34_djf_c"]).copy(); oos=full.loc[full.sample_role.eq("out_of_sample")].dropna(subset=["nino34_djf_c"]).copy()
 if main.empty or oos.empty: raise ValueError("Historical or out-of-sample winter sample is empty")
 tests,comp=_surrogate_tests(main,"nino34_djf_c","hadisst_based_nino34",el,la,reps,seed,float(cfg["yasuda_period_years"]))
 tests_df=pd.DataFrame(tests); tests_df["p_fdr_bh_all8"]=np.nan; tests_df["p_fdr_bh_six_bins"]=np.nan
 for source,idx in tests_df.groupby("source").groups.items():
  tests_df.loc[idx,"p_fdr_bh_all8"]=multipletests(tests_df.loc[idx,"p_surrogate"],method="fdr_bh")[1]
  bin_idx=tests_df.loc[idx].index[tests_df.loc[idx,"tide_year"].notna()]
  tests_df.loc[bin_idx,"p_fdr_bh_six_bins"]=multipletests(tests_df.loc[bin_idx,"p_surrogate"],method="fdr_bh")[1]
 # Fixed-pattern holdout: report the observed years and contrasts, without testing or re-fitting.
 oos_target=oos.tide_year.isin(target); oos_el=oos.tide_year.isin(el); oos_la=oos.tide_year.isin(la)
 oos_nino={"oos_start_year":int(oos.year.min()),"oos_end_year":int(oos.year.max()),"n_years":int(len(oos)),"n_effective_cycles":len(oos)/float(cfg["yasuda_period_years"]),"n_targeted_bin_years":int(oos_target.sum()),"mean_target_bins_c":float(oos.loc[oos_target,"nino34_djf_c"].mean()) if oos_target.any() else None,"mean_remaining_bins_c":float(oos.loc[~oos_target,"nino34_djf_c"].mean()) if (~oos_target).any() else None,"elnino_bin_mean_c":float(oos.loc[oos_el,"nino34_djf_c"].mean()) if oos_el.any() else None,"lanina_bin_mean_c":float(oos.loc[oos_la,"nino34_djf_c"].mean()) if oos_la.any() else None,"registered_direction_score_c":float(oos.loc[oos_el,"nino34_djf_c"].mean()-oos.loc[oos_la,"nino34_djf_c"].mean()) if oos_el.any() and oos_la.any() else None,"inference":"descriptive only; fewer than one effective nodal cycle"}
 # Pre-instrumental tree-ring SOI sensitivity check (the same reconstruction used by Yasuda). Positive SOI points toward La Niña.
 proxy=parse_stahle_soi_proxy(root/cfg["soi_proxy_file"])["soi_proxy"]; proxy=proxy.loc[int(cfg["proxy_start_year"]):int(cfg["proxy_end_year"])].dropna()
 proxy_phase=_phase_table(proxy,float(cfg["yasuda_epoch_year"]),float(cfg["yasuda_period_years"]),float(cfg["yasuda_djf_offset"]),"soi_proxy",{int(y):"stahle_proxy_preinstrumental_sensitivity" for y in proxy.index})
 proxy_tests,proxy_comp=_surrogate_tests(proxy_phase,"soi_proxy","stahle_proxy_preinstrumental",el,la,reps,seed+1,float(cfg["yasuda_period_years"])); tests_df=pd.concat([tests_df,pd.DataFrame(proxy_tests)],ignore_index=True,sort=False)
 tests_df["p_fdr_bh_all8"]=np.nan; tests_df["p_fdr_bh_six_bins"]=np.nan
 for source,idx in tests_df.groupby("source").groups.items():
  tests_df.loc[idx,"p_fdr_bh_all8"]=multipletests(tests_df.loc[idx,"p_surrogate"],method="fdr_bh")[1]
  bin_idx=tests_df.loc[idx].index[tests_df.loc[idx,"tide_year"].notna()]
  tests_df.loc[bin_idx,"p_fdr_bh_six_bins"]=multipletests(tests_df.loc[bin_idx,"p_surrogate"],method="fdr_bh")[1]
 # RONI is a season-centered 3-month index; January rows are the DJF values.
 roni=_djf_roni(root/cfg["roni_file"],int(cfg["roni_djf_center_month"])); roni_role={int(y):"roni_consistency" for y in roni.index}; roni_phase=_phase_table(roni,float(cfg["yasuda_epoch_year"]),float(cfg["yasuda_period_years"]),float(cfg["yasuda_djf_offset"]),"roni_djf_c",roni_role)
 roni_comp=roni_phase.loc[roni_phase.tide_year.isin(target)].groupby("tide_year").agg(mean_roni_djf_c=("roni_djf_c","mean"),n=("roni_djf_c","count"),first_year=("year","min"),last_year=("year","max")).reset_index()
 # Astronomy: PyEphem node-longitude regression and declination standstill intervals.
 nodes,standstills,astro=astronomical_lunar_cycles(cfg["astronomy_start"],cfg["astronomy_end"],int(cfg["astronomy_step_hours"]),int(cfg["standstill_minimum_separation_years"]),float(cfg["standstill_peak_prominence_deg"]))
 lo,hi=map(float,cfg["astronomical_period_bounds_years"]); diff=abs(astro["node_longitude_period_years"]-astro["standstill_interval_mean_years"])
 expected_standstill=list(map(int,cfg["expected_standstill_years"]))
 near={year:bool((standstills.standstill_year-year).abs().min()<=1) for year in expected_standstill}
 if not (lo<=astro["node_longitude_period_years"]<=hi and lo<=astro["standstill_interval_mean_years"]<=hi and diff<=float(cfg["maximum_node_standstill_period_difference_years"]) and all(near.values())):
  raise ValueError(f"Astronomical cross-check failed: {astro}; expected peak-year checks {near}")
 # Store transparent null distribution bands for every tide-year composite.
 sur=phase_randomized_surrogates(main.nino34_djf_c.to_numpy(),reps,seed)
 allcomp=[]
 for tide_year in range(int(np.floor(float(cfg["yasuda_period_years"])))+1):
  mask=main.tide_year.to_numpy()==tide_year
  if not mask.any(): continue
  allcomp.append({"tide_year":tide_year,"mean_nino34_djf_c":float(main.loc[mask,"nino34_djf_c"].mean()),"n":int(mask.sum()),"null_95_low_c":float(np.quantile(sur[:,mask].mean(axis=1),.025)),"null_95_high_c":float(np.quantile(sur[:,mask].mean(axis=1),.975)),"registered_group":"El_Nino" if tide_year in el else "La_Nina" if tide_year in la else "other"})
 comp_all=pd.DataFrame(allcomp)
 # Additional fixed-pattern holdout summary; results never enter in-sample tests.
 proxy_summary={"sample_start_year":int(proxy.index.min()),"sample_end_year":int(proxy.index.max()),"n_years":int(len(proxy)),"n_effective_cycles":len(proxy)/float(cfg["yasuda_period_years"]),"mean_soi_el_nino_bins":float(proxy_phase.loc[proxy_phase.tide_year.isin(el),"soi_proxy"].mean()),"mean_soi_lanina_bins":float(proxy_phase.loc[proxy_phase.tide_year.isin(la),"soi_proxy"].mean()),"registered_direction_score_soi":float(proxy_phase.loc[proxy_phase.tide_year.isin(la),"soi_proxy"].mean()-proxy_phase.loc[proxy_phase.tide_year.isin(el),"soi_proxy"].mean())}
 # Persist results.
 tables=root/"results/tables"; figures=root/"results/figures"; tables.mkdir(parents=True,exist_ok=True); figures.mkdir(parents=True,exist_ok=True)
 full.to_csv(tables/TABLES["T-LUN-01"],index=False); comp_all.to_csv(tables/TABLES["T-LUN-02"],index=False); tests_df.to_csv(tables/TABLES["T-LUN-03"],index=False)
 proxy_phase.to_csv(tables/TABLES["T-LUN-08"],index=False); proxy_comp.to_csv(tables/TABLES["T-LUN-09"],index=False)
 nodes.to_csv(tables/TABLES["T-LUN-05"],index=False); standstills.to_csv(tables/TABLES["T-LUN-06"],index=False); roni_comp.to_csv(tables/TABLES["T-LUN-07"],index=False)
 main_bins=tests_df.loc[(tests_df.source=="hadisst_based_nino34")&tests_df.test.eq("six_target_bins_minus_remaining_bins")].iloc[0]
 dir_test=tests_df.loc[(tests_df.source=="hadisst_based_nino34")&tests_df.test.eq("registered_direction_score")].iloc[0]
 summary={"historical_nino34_source":"NOAA PSL HadISST-based long Niño 3.4 anomaly, 1981-2010 base","nino_monthly_first_valid":str(nino.first_valid_index().date()),"nino_monthly_last_valid":str(nino.last_valid_index().date()),"nino_monthly_rows":int(len(nino)),"nino_monthly_missing":int(nino.isna().sum()),"djf_first_valid_year":nfirst,"djf_last_valid_year":nlast,"registered_in_sample_start":int(cfg["in_sample_start_year"]),"actual_in_sample_start":int(main.year.min()),"in_sample_end":int(main.year.max()),"in_sample_years":int(len(main)),"effective_cycles_in_sample":len(main)/float(cfg["yasuda_period_years"]),"out_of_sample":oos_nino,"proxy":proxy_summary,"roni_first_djf_year":int(roni.index.min()),"roni_last_djf_year":int(roni.index.max()),"roni_djf_rows":int(len(roni)),"surrogate_replications":reps,"random_seeds":{"nino34":int(seed),"proxy":int(seed+1)},"tested_individual_tide_year_bins":target,"individual_bin_tests_n":6,"all_primary_family_statistics_n":8,"primary_six_bins_vs_other_effect_c":float(main_bins.observed_effect),"primary_six_bins_vs_other_p":float(main_bins.p_surrogate),"primary_six_bins_vs_other_q_bh_all8":float(main_bins.p_fdr_bh_all8),"registered_direction_score_c":float(dir_test.observed_effect),"registered_direction_p_surrogate_one_sided":float(dir_test.p_surrogate),"astronomy":astro,"node_standstill_period_abs_difference_years":diff,"standstill_reference_checks":near,"astronomy_method":"PyEphem 4.2.1 geocentric ecliptic node crossings and geocentric declination maxima; configured six-hour grid","intervals":"No interpolation of missing SST months; phase-randomized surrogate null bands are not confidence intervals","interpretation":"possible association only; deterministic tide phase is not Granger-tested and is not used to forecast ENSO"}
 (tables/TABLES["T-LUN-04"]).write_text(json.dumps(summary,indent=2),encoding="utf-8")
 # Two registered, 300-dpi figures.
 main_test_q=tests_df.loc[(tests_df.source=="hadisst_based_nino34")&tests_df.test.eq("six_target_bins_minus_remaining_bins"),"p_fdr_bh_all8"].iloc[0]
 takeaway=f"Six registered tide-year bins vs remaining: {main_test_q:.3f} BH-adjusted across eight planned statistics; effective sample is about {len(main)/float(cfg['yasuda_period_years']):.1f} nodal cycles."
 fig=_plot_composite(comp_all,int(main.year.min()),int(main.year.max()),"NOAA PSL long HadISST-based Niño 3.4",list(map(int,cfg["nino_base_period"])),takeaway); fig.savefig(figures/f"{FIGURES[0]}.png",dpi=int(cfg["figure_dpi"])); plt.close(fig)
 astro_take=f"Ascending-node regression gives {astro['node_longitude_period_years']:.3f} years; standstill spacing gives {astro['standstill_interval_mean_years']:.3f} years."
 fig=_plot_astronomy(standstills,"PyEphem 4.2.1",astro_take,expected_standstill); fig.savefig(figures/f"{FIGURES[1]}.png",dpi=int(cfg["figure_dpi"])); plt.close(fig)
 # Registry remains the single entry point for downstream report/dashboard content.
 regpath=root/"results/registry.json"; reg=json.loads(regpath.read_text(encoding="utf-8")) if regpath.exists() else {"schema_version":1,"stage_fingerprints":{},"results":{}}; reg.setdefault("results",{}); ids=list(TABLES)+list(FIGURES)
 for rid in ids: reg["results"].pop(rid,None)
 start,end=str(main.year.min()),str(oos.year.max()); counts={**{k:len(pd.read_csv(tables/v)) for k,v in TABLES.items()},FIGURES[0]:None,FIGURES[1]:None}
 for rid,path in TABLES.items(): reg["results"][rid]=register_result(rid,"table",Path("results/tables")/path,STAGE,{"config":"analysis.yaml:phase10","seed":seed,"surrogates":reps},counts[rid],(start,end))
 for rid in FIGURES: reg["results"][rid]=register_result(rid,"figure",Path("results/figures")/f"{rid}.png",STAGE,{"dpi":int(cfg["figure_dpi"])},None,(start,end))
 reg.setdefault("stage_fingerprints",{})[STAGE]=_fingerprint(settings); regpath.write_text(json.dumps(reg,indent=2),encoding="utf-8")

def check(settings)->bool:
 cfg=settings.analysis.get("phase10"); root=settings.root
 if not cfg:return False
 regpath=root/"results/registry.json"
 if not regpath.is_file():return False
 reg=json.loads(regpath.read_text(encoding="utf-8"))
 if reg.get("stage_fingerprints",{}).get(STAGE)!=_fingerprint(settings):return False
 if not all((root/p).is_file() for p in OUTPUTS):return False
 if not all(rid in reg.get("results",{}) for rid in [*TABLES,*FIGURES]):return False
 comp=pd.read_csv(root/"results/tables"/TABLES["T-LUN-02"]); tests=pd.read_csv(root/"results/tables"/TABLES["T-LUN-03"]); summ=json.loads((root/"results/tables"/TABLES["T-LUN-04"]).read_text(encoding="utf-8")); peaks=pd.read_csv(root/"results/tables"/TABLES["T-LUN-06"])
 if not set(range(int(np.floor(float(cfg["yasuda_period_years"])))+1)).issubset(set(comp.tide_year.astype(int))):return False
 if len(tests.loc[(tests.source=="hadisst_based_nino34")&tests.test.str.startswith("tide_year_")])!=6:return False
 if int(summ["out_of_sample"]["n_years"])<1 or float(summ["effective_cycles_in_sample"])<6:return False
 if not (float(cfg["astronomical_period_bounds_years"][0])<=summ["astronomy"]["node_longitude_period_years"]<=float(cfg["astronomical_period_bounds_years"][1])):return False
 if not all(bool((peaks.standstill_year-y).abs().min()<=1) for y in cfg["expected_standstill_years"]):return False
 if tests.loc[tests.source.eq("hadisst_based_nino34"),"p_fdr_bh_six_bins"].notna().sum()!=6:return False
 return True
