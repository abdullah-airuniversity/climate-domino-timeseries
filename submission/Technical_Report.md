# From the Moon to the Kitchen? Testing the Evidence Along a Climate–Food Price Pathway

**DS-473 Time Series Analysis — Final report**
**Data cut-off:** Actual endpoints vary by series; see `data/MANIFEST.md`. Report revised 6 December 2026.

**Scope note:** “From the Moon to the Kitchen” is a question and presentation hook, not the study's conclusion. The arrows in the proposed pathway are hypotheses. This observational project estimates associations and predictive performance; it does not identify causal effects along the full chain.

## Abstract

This study examines whether climate variability is associated with a linked pathway from ENSO through rainfall, agriculture, food prices, inflation, and Pakistan’s policy rate. It combines monthly Pakistan rainfall and macroeconomic series, global regional rainfall and commodity data, annual crop yields, and a supplementary lunar nodal-cycle replication. Tests use Benjamini–Hochberg false discovery rate correction where applicable, and inflation forecasts use expanding-window rolling origins. The clearest Pakistan result is a positive association between preceding-season RONI and Rabi rainfall (+15.28 mm/°C nationally; BH q=0.034). The corresponding Kharif slopes and Pakistan ENSO episode-warning tests are not robust. Global rainfall associations are heterogeneous, with 3 of 10 regional-season omnibus tests surviving FDR; annual crop-yield and global commodity-lag tests are null after correction. In the lunar replication, the primary six-bin Niño 3.4 contrast is −0.014 °C (q=0.907); a directional score does not survive correction (q=0.088). Climate-plus-controls SARIMAX improves on seasonal-naive at some horizons, but does not significantly outperform univariate SARIMA at any horizon. The results indicate selected regional and seasonal associations, not an unbroken causal chain.

## 1. Introduction and research questions

Climate variability can affect rainfall and agricultural conditions, while food prices and inflation also respond to exchange rates, energy, global trade, policy, and domestic market structure. This project tests whether the proposed links can be measured in available data without assuming that one link transmits a shock to the next. Pakistan is the primary case study, followed by global comparisons; lunar analysis is supplementary.

The registered questions are: **RQ1** whether the 18.6-year lunar nodal tidal cycle is associated with ENSO timing; **RQ2** how ENSO phases are associated with rainfall, drought, and wet/flood indicators across regions; **RQ3** whether global climate variations are associated with crop yields and commodity prices; **RQ4** how climate indicators align with Pakistan rainfall, crop production, food inflation, and policy rates; and **RQ5** whether climate variables improve Pakistan food-inflation forecasts over conventional time-series models.

## 2. Literature review

Prior work documents regionally varying ENSO–precipitation teleconnections and crop-specific yield responses rather than one global sign (Curtis & Adler, 2008; Iizumi et al., 2014). Pakistan studies examine ENSO and seasonal rainfall prediction, including evidence of potential forecast value for summer rainfall and regional/phase heterogeneity (Adnan et al., 2016; Kazmi et al., 2023; Virk & Ullah, 2026). Food-price and inflation studies motivate controls for global commodities, exchange rates, and broader weather exposure (Ubilava, 2017; Kotz et al., 2024). SPI interpretation follows WMO/GWP guidance; forecast validation uses time-ordered methods (WMO & GWP, 2016; Bergmeir et al., 2018).

Yasuda (2018) reports a DJF ENSO composite by selected tide-years after maximum diurnal tide. Ray (2007) cautions that short records make weak 18.6-year signals difficult to distinguish from broad bidecadal variability. Joshi et al. (2023) model nodal-cycle effects on broader climate variables, which is not an empirical ENSO replication. A targeted search did not identify a verified study covering the complete monthly Pakistan chain and climate-augmented forecast comparison; this is a gap not found in the search, not proof that no such work exists. Verified sources and search limitations are detailed in `LITERATURE.md` and `report/references.bib`.

## 3. Data

Raw files are catalogued in `data/MANIFEST.md` with source URL, acquisition date, units, frequency, coverage, row count, missingness, quirks, terms, and SHA-256. Raw data are immutable; transformations are implemented in code. NOAA's RONI is the three-month running mean of relative Niño 3.4 SST anomalies after subtracting the tropical-mean SST anomaly; each value is indexed by its season-center month. NOAA CPC adopted RONI for ENSO monitoring in February 2026 ([NOAA definition](https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso/roni/)). The project's five-consecutive-indexed-season phase rule is an analysis rule, not NOAA's official episode label. SPI-3 is a standardized three-month precipitation accumulation used as a meteorological drought indicator; it is not a crop-stress or flood-inundation measure. Food CPI YoY is the annual percentage change in a weighted national food and non-alcoholic beverages consumer-price index, not an individual item quote. World Bank commodity prices are international USD benchmarks, not Pakistan retail prices.

| Component | Source / measure | Actual coverage and frequency | Limitation |
|---|---|---|---|
| ENSO | NOAA CPC RONI; NOAA PSL long Niño 3.4 for lunar replication | RONI monthly from 1950; Niño 3.4 valid 1870-01–2026-09 | NOAA file has three future sentinel months; complete DJF starts 1871 |
| Rainfall / drought | DWD GPCC Monthly v2025, 0.5° rainfall; anomalies and SPI | Global and Pakistan monthly regional data 1981-01–2026-08 | CHIRPS v3 retrieval incomplete; GPCC is coarser |
| Crops | FAOSTAT production, area, and yield | Annual world and Pakistan series through 2024 | Annual aggregation and few independent ENSO episodes |
| Commodities | World Bank Pink Sheet wheat, rice, maize, soybean, sugar, oil | Monthly through 2026-10 | Global nominal prices do not measure local retail pass-through |
| Inflation / prices | World Bank inflation database and PBS food CPI reviews | Pakistan food CPI index 2008-07–2026-10 | Seven item annexure months remain unavailable |
| Controls / policy | SBP exchange rates and policy target; oil and world prices | Monthly aligned samples vary by model | Policy decisions are event-dated; converted to monthly state |
| Lunar proxy | NOAA NCEI/Stahle winter tree-ring SOI | Reconstruction 1706–1977; sensitivity subset 1706–1866 | Same proxy used by Yasuda; not independent replication |

Actual end dates differ by series and model. The manifest is the authoritative full coverage inventory. Annual data remain annual and are never upsampled. The common monthly processed panel contains data through 2026-10, but rainfall ends 2026-08 and forecast scoring ends earlier where complete predictors are required.

## 4. Methods

Hypotheses and directions were registered in `HYPOTHESES.md` before confirmatory tests. The workflow includes EDA/STL, ADF and KPSS diagnostics, prewhitened cross-correlations with placebo shifts, and Granger predictive-precedence tests on stationary variables with AIC primary and BIC sensitivity. Granger tests are not causal evidence; deterministic lunar phase is not Granger-tested. Pakistan seasonal rainfall uses preceding-season RONI; SPI-3 identifies drought episodes. Annual crop comparisons use rank methods due to small samples. The Pakistan VAR is assessed for stability, residual diagnostics, impulse responses with moving-block bootstrap intervals, ordering sensitivity, and FEVD. Forecasts compare naive, seasonal-naive, SARIMA, and climate-plus-controls SARIMAX using time-ordered expanding-window origins at 1, 3, 6, and 12 months. Future exogenous variables are held at the last available one-month-lagged value; climate and economic controls are bundled in SARIMAX. Lunar tests use the verified Yasuda tide-year definition, 5,000 seeded phase-randomized surrogates, FDR correction, and a descriptive post-2015 holdout. Frequencies, exclusions, and deviations are documented in `DECISIONS.md`.

## 5. Results

### RQ1: Lunar cycle and ENSO

The NOAA PSL HadISST-based DJF Niño 3.4 sample covers 1871–2015 (145 winters; about 7.79 effective nodal cycles), not the registered 1867 start because the chosen series does not cover the earlier years. The primary six tide-year bins versus remaining years contrast is −0.014 °C (surrogate p=0.907; BH q=0.907). The directional score is +0.457 °C (one-sided p=0.011; BH q=0.088 across eight planned statistics), so it does not pass 5% FDR. No individual tide-year bin survives its six-test FDR family. The 2016–2026 holdout covers only 0.59 cycles and is descriptive. The Stahle SOI sensitivity direction score is +3.613 index units (p=0.004; proxy-family q=0.032), but uses the same proxy reconstruction as Yasuda. Astronomical estimates are 18.6133 years by ascending-node regression and 18.6260 years by standstill spacing (T-LUN-03–06; F-LUN-01–02). Primary empirical evidence for the specified lunar–ENSO composite is not supported; the proxy result is not independent confirmation.

![Lunar tide-year ENSO composite (F-LUN-01)](../results/figures/F-LUN-01.png)

![Astronomical lunar standstill cross-check (F-LUN-02)](../results/figures/F-LUN-02.png)

### RQ2: ENSO and rainfall / drought

Global episode-level composites show FDR-significant omnibus differences in 3/10 region-seasons: Argentina/Pampas summer (q=0.014), Indonesia wet season (q=0.017), and Southern Africa summer (q=0.017). No pairwise contrast survives FDR. In Pakistan, preceding-season RONI is positively associated with Rabi rainfall nationally (+15.28 mm/°C; q=0.034) and in Islamabad, Azad Kashmir, KP, and Punjab. Kharif slopes are not significant after correction. The Rabi regional heterogeneity test is significant, but its covariance rank is deficient; Kharif heterogeneity is not. None of eight registered ENSO phase early-warning risk differences for drought/wet indicators survives BH-FDR. These outcomes are not validated flood forecasts (T-PAK-02–08; T-GLB-03–04, T-GLB-07–08; F-PAK-02; F-GLB-01).

![Pakistan ENSO early-warning contingency results (F-PAK-02)](../results/figures/F-PAK-02.png)

![Regional global rainfall composites (F-GLB-01)](../results/figures/F-GLB-01.png)

### RQ3: Climate, crops, and world commodity prices

There are no BH-significant outcomes among 18 Pakistan annual crop tests or 18 world crop yield tests. Drought/flood exposure groups are small. No ENSO lag among 65 prewhitened global commodity cross-correlations or 65 oil-controlled HAC regressions survives BH-FDR. Null aggregate results do not rule out local or crop-specific effects (T-PAK-09; T-GLB-05–06; F-EDA-07; F-GLB-02).

![World crop yield associations (F-GLB-02)](../results/figures/F-GLB-02.png)

### RQ4: Pakistan rainfall, food inflation, and policy

Prewhitened monthly cross-correlations associate SPI-3 with food CPI YoY at lag 10 (r=−0.267, BH q=0.004), world wheat at lag 1 (r=0.214, q=0.049), and world rice at lag 5 (r=−0.256, q=0.004). These bivariate lag associations do not identify causal effects. AIC-primary Granger tests do not survive five-link FDR; BIC sensitivity includes links, showing lag-choice sensitivity. The seven-variable Pakistan VAR is stable but rejects residual whiteness and normality; downstream IRF intervals include zero. FEVD estimates are conditional on this diagnostically weak model. Food CPI–policy rate evidence is weak/inconclusive: the lag-2 cross-correlation is near the FDR threshold, Granger tests do not survive correction, and food CPI contributes little to policy-rate FEVD compared with own/headline CPI shocks (T-LAG-03; T-GR-01; T-VAR-01–06; T-FEVD-01; F-IRF-01–02).

![Pakistan impulse responses and uncertainty (F-IRF-01)](../results/figures/F-IRF-01.png)

Item-level perishable/staple pass-through was not testable because seven historical PBS annexure months remain unavailable. No substitute data were used. Aggregate food CPI source transition and overlap checks are recorded in the manifest and provenance table.

### RQ5: Climate value in inflation forecasts

Each model/horizon has 76 common expanding-window origins. Climate-plus-controls SARIMAX improves MAE over seasonal-naive by 11.96, 9.02, and 5.20 percentage points at 1, 3, and 6 months (BH-adjusted p<0.003). At 12 months the improvement is −1.90 points and is not significant (q=0.199). Against univariate SARIMA, no horizon is significant after correction (0/4; smallest q=0.321). A post-hoc exploratory matched-origin ablation compares climate-plus-controls SARIMAX directly with a controls-only SARIMAX. Mean absolute-error improvement from adding the climate block is −0.009, −0.029, −0.031, and +0.106 percentage points at 1, 3, 6, and 12 months, respectively; every 95% HAC interval includes zero, and none of the four BH-adjusted tests is significant (smallest q=0.258). Thus climate predictors add no demonstrated forecast accuracy under this model, sample, and predictor-availability rule. This is predictive attribution within the model comparison, not a causal effect. SARIMAX intervals under-cover nominal 95% at several horizons; exogenous inputs are held at their latest lagged value (T-FCST-01–05; F-FCST-01–02).

![Rolling-origin forecast comparison (F-FCST-01)](../results/figures/F-FCST-01.png)

## 6. Pakistan case studies

**1998–2002 drought:** ENSO and SPI/rainfall records describe severe drought episodes, including SPI-3 near −2.8; Pakistan’s monthly food CPI begins in 2008, so the price pathway cannot be measured for this episode. **2010–11 La Niña/flood:** August 2010 event coincides with food CPI above a seasonal-naive benchmark, but a useful uncertainty interval is unavailable and global commodity shocks co-occur. **2015–16 El Niño:** a strong event is observed, but registered Pakistan seasonal and warning tests do not establish uniform downstream effects. **2022 floods/rupee crisis:** flooding and severe macro-financial stress co-occur; the event comparison cannot isolate flood contribution from depreciation, commodity, and policy conditions. **2025 monsoon event:** the limited event window appears in a disinflationary context, showing that an event indicator alone does not determine food inflation (T-PAK-06–10; T-EDA-06; T-FCST-05; F-PAK-01–03).

## 7. Discussion and conclusion

The evidence does not establish a continuous Moon-to-kitchen causal chain. The clearest measured Pakistan climate association is preceding-season RONI with Rabi rainfall; Kharif and episode-warning findings are not robust. Global rainfall results vary by region; aggregate crop and commodity results are not significant after the registered correction. Selected rainfall and global-price indices have bivariate lag associations with food inflation, but these do not identify pass-through. Pakistan VAR diagnostics limit dynamic interpretation. The exploratory matched-origin ablation finds no significant forecast gain from adding climate predictors to the economic controls, and the climate-plus-controls model also does not significantly outperform univariate SARIMA. Null findings should be read alongside limited power, coarse and annual aggregation, and short overlapping coverage. Complete item-level price history, finer crop-area-weighted climate exposure, and longer independent proxies remain valuable data needs.

## 8. Limitations and proposal deviations

1. CHIRPS v3 download was incomplete; GPCC v2025 0.5° rainfall was selected for complete coverage. Its resolution is coarser than the proposal’s preferred CHIRPS data.
2. Seven PBS monthly item annexures (2022-07–2022-12 and 2024-02) remain unavailable; item-level timing is omitted without substitution.
3. Niño 3.4 historical data begin in 1870, so the complete DJF sample begins in 1871; fewer than eight effective cycles remain and the holdout is shorter than one cycle.
4. The Stahle proxy is the same reconstruction used by Yasuda, not an independent replication.
5. Pakistan VAR residual whiteness and normality fail despite stability; IRF/FEVD results are conditional and non-causal.
6. A global VAR was not estimated because no defensible processed global monthly rainfall/inflation aggregate exists.
7. Climate and controls are bundled in SARIMAX; climate’s isolated forecast value is unknown. Sample length, held-last exogenous inputs, and interval undercoverage limit forecast use.
8. Item-level pass-through and formal structural-break tests are untestable under available data and registered sample rules. Further deviations are documented in `DECISIONS.md` and `DATA_BLOCKERS.md`.

## 9. Reproducibility and audit trail

Dependencies are pinned in `requirements.txt` and `pyproject.toml`; random seed is 473. From repository root, rebuild with `.venv/Scripts/python.exe run_all.py` on Windows and test with `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`. Raw files are immutable; processed outputs, tables, and figures are built through the ordered pipelines and recorded in `results/registry.json`. Full source inventory is in `data/MANIFEST.md`; phase verification is in `logs/verification_log.md`; decisions and blockers are in `DECISIONS.md` and `DATA_BLOCKERS.md`. Canonical column definitions are in `docs/DATA_DICTIONARY.md`.

## References

Full verified references are in `report/references.bib`. Core citations used here include Adnan et al. (2016), Kazmi et al. (2023), Virk and Ullah (2026), Curtis and Adler (2008), Iizumi et al. (2014), Ubilava (2017), Kotz et al. (2024), WMO/GWP (2016), Bergmeir et al. (2018), Yasuda (2018), Ray (2007), Joshi et al. (2023), and Stahle et al. (1998). Verification notes and search limitations are in `LITERATURE.md`.

## Appendix A. Diagnostic inventory

Registered outputs include EDA/STL, stationarity diagnostics, 125 lag tests and placebo shifts, five Granger links, Pakistan and global rainfall/crop/commodity comparisons, VAR stability and residual diagnostics, bootstrap IRFs, FEVD, rolling-origin forecasts, and lunar surrogate/proxy/astronomical checks. Exact values, intervals, test counts, and sample sizes are in the identified result tables under `results/tables/` and `results/registry.json`.

## Appendix B. Data dictionary

See `docs/DATA_DICTIONARY.md` for column definitions, units, frequency, and missingness for the monthly, annual, and regional rainfall/SPI Parquet files: `data/processed/monthly_master.parquet`, `annual_master.parquet`, and `pakistan_rainfall_spi_monthly.parquet`.
