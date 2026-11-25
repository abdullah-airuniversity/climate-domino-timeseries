# Phase 3: Pre-registered hypotheses

**Registration status:** Registered before running any Phase 3–10 hypothesis tests.  
**Project:** DS-473, *From the Moon to the Kitchen: Investigating the Global Climate Domino Effect on Agriculture, Food Prices and Inflation*  
**Registration date:** 2026-11-25 (Asia/Karachi).  
**Data cut-offs:** Use each series only through its actual last available observation recorded in `data/MANIFEST.md`; never extend or impute a source endpoint silently.  
**Scope note:** These are testable association/prediction hypotheses, not causal claims. The operational dataset choices already logged in `DECISIONS.md` apply (including GPCC v2025 rainfall in place of incomplete CHIRPS, and the explicit World Bank/PBS food-CPI splice).

## General analysis rules registered in advance

1. Analyze the Pakistan chain first, then global regions/commodities, then the supplementary lunar question. Monthly and annual samples remain separate; annual observations are never upsampled.
2. Outcomes, periods, controls, seasonal definitions, lags, event thresholds, and model comparisons below are fixed before viewing hypothesis-test results. Report all tested outcomes, regions, lags, subgroups, and model horizons, including null/negative findings.
3. Use time-series-appropriate uncertainty (HAC/Newey–West or block bootstrap where serial dependence applies). Report effect sizes, confidence intervals, sample sizes, and exact periods in addition to p-values.
4. For each family of multiple tests, control the false discovery rate using Benjamini–Hochberg at `q=0.05`. The family is defined in each hypothesis below; report the number of tests before and after exclusions. Do not choose lags by looking at outcome p-values. Where model lag order is needed, select it within the training/sample used for that test using AIC, with BIC sensitivity reported.
5. Use terms such as **associated with**, **helps predict**, and **precedes**. Granger tests are predictive precedence tests only. Do not use deterministic lunar phase in a Granger test.
6. If a source does not support a registered test (coverage, definition, or frequency), mark it **not testable** with the reason and do not substitute an unregistered series or threshold.

## Registered hypotheses

### H1 — Pakistan season dependence (RQ4; primary)

- **Question:** Is ENSO associated with Pakistan rainfall differently in Kharif and Rabi, including when ENSO is measured in the preceding season?
- **Outcome:** Pakistan national and configured provincial seasonal rainfall totals from GPCC, expressed as anomalies relative to each calendar season's 1981–2010 climatology. Kharif is June–September; Rabi is December–March.
- **Predictors / windows:** Seasonal mean RONI for the immediately preceding season and the outcome season; primary lag is preceding season only. El Niño and La Niña indicators are secondary categorical predictors using the preconfigured RONI threshold and persistence rule.
- **Primary test:** HAC regression of seasonal rainfall anomaly on preceding-season RONI, season, and their interaction; test the interaction and the two pre-specified seasonal slopes. Report the contemporaneous-season model as a separately labelled sensitivity analysis.
- **Expected sign:** Kharif slope negative; Rabi slope positive. Treat these as directional expectations, not assumed facts.
- **Multiplicity:** One family covering 2 seasons × 8 Pakistan regions (national plus seven configured regions), with BH-FDR `q=0.05`.

### H2 — El Niño / La Niña asymmetry (RQ2, RQ4)

- **Question:** Are El Niño and La Niña rainfall associations mirror images?
- **Outcome:** The H1 seasonal rainfall anomalies, with ENSO phase defined by the registered RONI threshold/persistence rule.
- **Primary test:** Compare El Niño and La Niña seasonal composites and estimate separate event-phase coefficients; test the contrast `El Niño coefficient + La Niña coefficient = 0` (mirror-symmetry null). Strong events are a pre-specified sensitivity stratum using absolute RONI `>=1.0`; the standard phase threshold remains primary.
- **Lag window:** Preceding season only, as in H1.
- **Expected sign:** Non-mirror asymmetry is plausible; no direction is imposed on the contrast.
- **Multiplicity:** One family across 2 seasons × 8 regions; BH-FDR `q=0.05`. Report event counts and do not interpret sparse strata with fewer than 5 independent ENSO episodes as confirmatory.

### H3 — Pakistan regional heterogeneity (RQ4)

- **Question:** Do ENSO–rainfall associations differ across Punjab, Sindh, Balochistan, Khyber Pakhtunkhwa, Gilgit-Baltistan, Azad Kashmir, and Islamabad?
- **Outcome / predictor:** Seasonal rainfall anomaly and preceding-season RONI as defined in H1.
- **Primary test:** Joint Wald test of region-by-RONI interaction terms, followed by region-specific estimates only if the omnibus test is reported; provide estimates regardless of significance.
- **Lag window:** Preceding season only.
- **Expected sign:** Regional effects are heterogeneous; no region-specific sign is asserted in advance.
- **Multiplicity:** The omnibus interaction is one primary test per season. Follow-up region-specific tests form a separate family (2 seasons × 7 regions), BH-FDR `q=0.05`.

### H4 — ENSO early-warning hit and false-alarm rates (RQ4)

- **Question:** How often are Pakistan ENSO episodes followed by rainfall drought or unusually wet/flood conditions?
- **Events:** Drought is national seasonal SPI-3 `<= -1.0`; unusually wet is seasonal rainfall anomaly `>= +1.0` climatological standard deviation. These are rainfall-based indicators, not direct hydrological flood observations.
- **Windows:** Each qualifying ENSO episode is evaluated in the following 3- and 6-month windows; event episodes, not overlapping individual months, are the counting unit. Also report event-level contingency tables with hits, misses, false alarms, and correct negatives.
- **Primary test:** Exact binomial confidence intervals and phase-versus-neutral risk differences; report sensitivity, precision, and false-alarm rate. Do not tune thresholds after observing results.
- **Expected sign:** El Niño is expected to be associated with higher drought risk and La Niña with higher unusually-wet risk, but both may be null or regionally inconsistent.
- **Multiplicity:** 2 phases × 2 outcomes × 2 windows (8 primary comparisons), BH-FDR `q=0.05`.

### H5 — Food-price pass-through timing (RQ4)

- **Question:** Do available perishable food prices move earlier than staple prices, and does aggregate food CPI respond later?
- **Outcomes:** PBS city/item monthly prices only for items, cities, and months with a verified source record; aggregate Pakistan food CPI MoM/YoY from the documented World Bank/PBS splice. The frequency of available data is monthly, so “weeks” cannot be resolved.
- **Predictors / windows:** Rainfall anomaly and SPI-3 shocks; estimate lags 0–12 months. Perishable items (tomato, onion) and staples (wheat flour, rice, sugar) are pre-labelled categories; do not reclassify after results.
- **Primary test:** Distributed-lag association models with a joint test of the pre-specified lag blocks 0–2 months (perishables), 3–12 months (staples), and aggregate food CPI. Report the full lag profile and uncertainty; do not report only a peak lag.
- **Expected sign:** Negative rainfall shocks are expected to precede increases in local food prices; perishable prices are expected to respond sooner than staples and aggregate CPI.
- **Multiplicity:** Item category × shock definition (SPI drought / rainfall anomaly) × lag block, BH-FDR `q=0.05`. The seven documented missing PBS annexure months remain missing; no values are filled from other months.

### H6 — Global prices versus local climate (RQ3, RQ4)

- **Question:** Do Pakistan food prices align more strongly with local rainfall conditions or with global commodity prices and exchange-rate movements?
- **Outcomes:** Pakistan food CPI and verified item prices; global controls are the corresponding World Bank wheat, rice, maize, soybean, sugar, and oil series where definitions match.
- **Predictors / windows:** Pre-specified lags 0–6 months for global price changes, exchange-rate changes, and local rainfall/SPI shocks. Compare a controls-only model (global prices, PKR/USD, oil) with a model adding local climate variables using the same observations.
- **Primary test:** HAC regression and nested-model partial `R²`/joint climate-block test; report matched-sample coverage and standardized effects. Model comparison is associative, not causal.
- **Expected sign:** Global commodity price and PKR depreciation coefficients are expected positive; local climate effects are expected to vary by crop/item and region.
- **Multiplicity:** 6 commodities × 7 candidate lags plus the pre-specified climate block; BH-FDR `q=0.05` over coefficient tests, with the block test separately reported.

### H7 — Food inflation and SBP policy-rate timing (RQ4)

- **Question:** Do food-price shocks precede SBP target-rate changes after accounting for headline inflation and exchange-rate changes?
- **Outcome:** Monthly policy target-rate state and a separate flag for months with a rate decision/change; preserve event dates and the documented monthly carry-forward rule.
- **Predictors / windows:** Food CPI inflation lags 1–12 months; controls are headline inflation and PKR/USD changes. Restrict analysis to actual overlap where policy-rate and inflation data exist.
- **Primary test:** Joint test of food-inflation lag block (1–12 months) in a model for subsequent policy-rate changes, with HAC uncertainty; report the unconditional and control-adjusted versions. No interpolation of policy decision dates.
- **Expected sign:** Higher preceding food inflation may be followed by higher policy rates, but a null result is plausible because the policy rate responds to broader objectives.
- **Multiplicity:** One primary lag-block test plus 12 individual lag estimates; BH-FDR `q=0.05` applies to the 12 individual estimates.

### H8 — Incremental climate forecast value (RQ5)

- **Question:** Do climate indicators improve Pakistan food-inflation forecasts beyond conventional time-series baselines and macro controls?
- **Target / horizons:** Pakistan food CPI YoY; horizons 1, 3, 6, and 12 months. Models fixed in advance: last-value naive, seasonal-naive, SARIMA, and SARIMAX with climate and controls. A VAR is included only if its required variables have a common usable sample and diagnostics permit it.
- **Evaluation:** Expanding-window rolling-origin splits in time order; initial training window at least 120 monthly observations. All transforms and model selection are refit using training data only. Compare identical origins for every model. No future observed rainfall, ENSO, or other exogenous values may be supplied at forecast time; use only predictors available by the forecast origin unless a documented real-time forecast archive exists.
- **Primary metric / test:** MAE is primary; RMSE and MAPE are secondary (MAPE limitations reported). Diebold–Mariano comparison against the seasonal-naive baseline with horizon-appropriate variance correction; report intervals and conditional shock/normal results using the fixed event definitions from H4.
- **Expected sign:** Climate-augmented SARIMAX may improve some horizons or shock periods; improvement is not presumed.
- **Multiplicity:** 3 climate-augmented horizon comparisons (1, 3, 6, 12 months) against the seasonal-naive primary baseline, BH-FDR `q=0.05`; other baseline comparisons are labelled secondary.

### H9 — Signal attenuation along the chain (RQ2–RQ4)

- **Question:** Does the strength of association decline across adjacent observed links from ENSO to rainfall, crops, food prices, and inflation?
- **Primary test:** For each link with adequate frequency/overlap, estimate pre-specified standardized association/effect size using the same documented control set and report uncertainty and usable `n`. For annual crop outcomes, retain annual frequency and report the smaller sample separately. Do not infer mediation from these pairwise comparisons.
- **Expected sign:** No monotonic attenuation is assumed; identify the weakest link only among links that were actually estimable and report nulls equally.
- **Multiplicity:** One family of link-level primary estimates across the Pakistan chain, BH-FDR `q=0.05`; report number of estimable links and excluded links.

### H10 — Structural stability and pre-specified breaks (RQ4, RQ5)

- **Question:** Are the Pakistan climate/food-price associations stable across the 2008 food-price period and the 2022–23 rupee/inflation period?
- **Breaks:** Fixed candidate boundaries are January 2008 and January 2022, specified from the proposal; no data-selected break dates are confirmatory. If a formal multiple-break method is later reported, label it exploratory and correct for its search.
- **Primary test:** Interact the registered H1/H6 predictors with pre-/post-break indicators and test coefficient equality, using only series with sufficient observations on both sides. Require at least 60 usable monthly observations per regime; otherwise report not testable. Include a sensitivity model using December 2022 as the second boundary.
- **Expected sign:** Instability is plausible around both breaks; no direction is imposed.
- **Multiplicity:** Two candidate breaks × the H1/H6 primary association blocks, BH-FDR `q=0.05`.

### H11 — Supplementary lunar nodal-cycle association (RQ1)

- **Question:** Does the Dec–Feb Niño 3.4 series show a tide-year composite pattern consistent with the specific tide-years reported by Yasuda (2018)?
- **Exposure definition:** Use the verified Yasuda tide-year origin and the independent astronomical nodal/declination calculation; do not substitute a remembered phase origin. Verify both definitions before testing and document any discrepancy. The pre-specified years after maximum diurnal tide are El Niño years 1, 10, 13 and La Niña years 3, 12, 16, subject to confirmation against the opened paper.
- **Primary outcome / period:** Long Niño 3.4 record over the paper’s 1867–2015 replication period; NOAA RONI is a secondary consistency series over its available overlap, not a replacement for the historical proxy.
- **Primary test:** Composite contrast for the six registered tide-year bins against the remaining tide-year bins, plus the paper’s separately reported El Niño/La Niña sign pattern. Use cycle-level/block permutation or phase-preserving surrogates and report effective sample size in number of cycles; do not treat monthly observations as independent. Test the 2016-to-latest segment as out-of-sample, without refitting the pattern.
- **Expected sign:** The pre-specified tide-year pattern differs from zero in the reported directions; replication or out-of-sample failure is reported without changing the phase origin or bins.
- **Multiplicity:** Six tide-year-bin tests form one family, BH-FDR `q=0.05`; report all six and surrogate/permutation p-values. No Granger test on the deterministic lunar phase and no lunar-based ENSO forecasts.

## Deviations and amendments

No amendments are permitted after examining confirmatory test results. Any later data-availability exception or method change must be dated, justified in `DECISIONS.md`, labelled exploratory where appropriate, and reported alongside the registered analysis rather than silently replacing it.
