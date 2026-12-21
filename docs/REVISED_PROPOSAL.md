# Revised Project Proposal

## Title

**From the Moon to the Kitchen? Testing the Evidence Along a Climate–Food Price Pathway, with Pakistan as a Case Study**

The question mark is deliberate: the lunar link is a supplementary hypothesis, not an established mechanism. “Kitchen” is a public-facing shorthand for consumer food prices; the measured outcome is the national food and non-alcoholic beverages CPI, not the price of every household's groceries.

## Abstract

This project tests selected links in a proposed climate-to-food-price pathway: the 18.6-year lunar nodal cycle and ENSO timing; ENSO and regional rainfall; rainfall and agricultural outcomes; and climate and international prices in relation to Pakistan food-price inflation. It combines monthly climate and price series, annual crop yields, a global regional comparison, and a detailed Pakistan case study. The design is observational. It estimates associations and evaluates predictive performance; it does not identify causal effects or assume that a signal at one stage passes through every later stage.

The project uses NOAA's Relative Oceanic Niño Index (RONI) for modern ENSO analyses, DWD's GPCC monthly gauge-based precipitation analysis for rainfall, FAOSTAT annual crop data, World Bank Pink Sheet commodity prices, World Bank and Pakistan Bureau of Statistics (PBS) consumer price series, and State Bank of Pakistan macroeconomic indicators. The final analysis uses GPCC v2025 at 0.5° resolution because the proposed CHIRPS v3 acquisition was incomplete. The observed endpoints differ by source: GPCC rainfall ends in 2026-08, PBS food CPI in 2026-10, and FAOSTAT crop data in 2024. Full provenance and coverage are in `data/MANIFEST.md`.

The registered analysis finds some regional and seasonal ENSO–rainfall associations, but no evidence for a continuous Moon-to-inflation chain. The primary lunar composite is null after the specified test; annual crop and global commodity tests do not survive false-discovery-rate correction; and climate-plus-controls forecasts do not significantly outperform univariate SARIMA. The project therefore contributes a reproducible, multi-stage assessment and an honest account of which links remain uncertain.

## Problem and rationale

ENSO is a coupled ocean–atmosphere pattern that can shift seasonal rainfall in geographically distinct ways. A rainfall anomaly can affect crop conditions, but the size and timing of any production response depend on crop calendars, temperature, irrigation, planting area, storage, trade, and other conditions. International commodity prices and domestic food CPI are further shaped by exchange rates, energy and transport costs, trade policy, market structure, and consumer-basket weights. These are separate links to test, not automatic steps in a domino chain. ENSO rainfall impacts are region-dependent, and Pakistan research reports seasonal and spatial heterogeneity ([Curtis & Adler, 2008](https://doi.org/10.1111/j.1749-8198.2008.00105.x); [Adnan et al., 2016](https://psa.pastic.gov.pk/article/111732/influence-of-natural-forcing-phenomena-on-precipitation-of-pakistan)).

A further hypothesis, reported by Yasuda (2018), is that selected phases of the lunar nodal tidal cycle may be associated with ENSO timing. This result is not an established climate forecasting rule. A short record contains fewer than eight 18.6-year cycles in the project's primary SST sample, making the effective evidence much smaller than its 145 annual observations suggest. The lunar question is therefore secondary and is reported with cycle-aware surrogates, multiplicity correction, and a short descriptive holdout ([Yasuda, 2018](https://doi.org/10.1038/s41598-018-33526-4); [Ray, 2007](https://doi.org/10.1175/JCLI4193.1)).

## Aim and research questions

**Aim:** Assess whether selected climate indicators are associated with regional rainfall, crop-yield and price outcomes, and whether they add useful out-of-sample predictive information for Pakistan food CPI inflation.

1. Is the preregistered 18.6-year lunar tide-year pattern associated with DJF Niño 3.4 anomalies in the available historical record?
2. How do ENSO indicators relate to rainfall anomalies across selected global regions and Pakistan's Kharif and Rabi seasons?
3. Are ENSO/rainfall indicators associated with annual crop-yield anomalies and international commodity-price changes at the temporal and spatial resolution available?
4. How do Pakistan rainfall and international-price indicators align with national food CPI inflation, accounting for key observed macroeconomic controls?
5. Does a climate-plus-controls model improve Pakistan food-CPI forecasts over a univariate time-series model at 1, 3, 6, or 12 months ahead?

These questions concern association and prediction. A statistically significant lag, Granger test, VAR impulse response, or event chronology is not by itself a causal estimate. Granger tests address whether past values improve prediction conditional on a specified model; they do not establish intervention-based causation.

## Operational definitions

- **ENSO:** El Niño–Southern Oscillation. Modern analyses use NOAA CPC's RONI, the three-month running mean of Niño 3.4 SST anomalies relative to the tropical-mean anomaly, scaled to be comparable with traditional ONI. NOAA adopted RONI for event monitoring in February 2026. This project also uses the long NOAA PSL Niño 3.4 series for the historical lunar replication; it must not be described as interchangeable with modern RONI. The project’s threshold/persistence event labels are analysis definitions and should be distinguished from NOAA's official event bulletin convention. [NOAA RONI documentation](https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso/roni/).
- **Rainfall anomaly:** observed precipitation minus the fixed 1981–2010 calendar-month/season reference used by the analysis. GPCC is a monthly land-surface gauge analysis on a 0.5° grid in this project; it is not a daily extreme-rainfall or river-discharge record. [DWD GPCC product information](https://opendata.dwd.de/climate_environment/GPCC/html/download_gate.html).
- **Kharif and Rabi:** project-defined Pakistan seasonal windows: June–September and December–March, respectively. The corresponding RONI exposure windows are specified in the analysis configuration and documented in `DECISIONS.md`; interpret coefficients as seasonal associations.
- **SPI:** Standardized Precipitation Index, calculated from accumulated precipitation at a stated timescale. SPI-3 is a meteorological precipitation-deficit indicator. It does not directly measure soil moisture, streamflow, reservoir conditions, agricultural drought, or flood inundation. [WMO/GWP drought handbook](https://www.weather.gov/media/tbw/drought/WMO-GWP_Handbook_of_Drought_Indicators_and_Indices_2016.pdf).
- **Crop production, area, and yield:** FAOSTAT reports distinct annual measures. Production is harvested quantity; yield is production per harvested area. Annual national/world aggregates cannot resolve within-season exposure or district-level crop damage. The project tests yield anomalies and should not call them direct crop losses from a specific event. [FAOSTAT crop metadata](https://data.fao.org/catalog/iso/d24a448b-3b62-4c09-8c1d-4a39bb599876).
- **Commodity price:** World Bank Pink Sheet international benchmark prices in US dollars. They are not Pakistan retail prices and do not directly measure pass-through into domestic markets. [World Bank Pink Sheet](https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/world-bank-commodities-price-data-the-pink-sheet).
- **Food inflation:** percentage change in Pakistan's food and non-alcoholic beverages CPI, primarily reported year over year (YoY) for the forecast target. CPI is a weighted basket index, not a direct measurement of every food item's price. The World Bank/PBS boundary is retained and documented; PBS uses the 2015–16 base for its current CPI framework. [PBS price statistics and methodology](https://www.pbs.gov.pk/price-statistics/).
- **Flood event:** the three sourced event-month indicators in the project are selected case markers, not an exhaustive flood catalogue, severity measure, or hydrological outcome series. The separate wet-rainfall indicator is not a verified flood observation.
- **Forecast value:** improvement in time-ordered out-of-sample errors against an explicitly named benchmark. A climate-plus-controls model does not isolate climate's contribution unless compared with a matched controls-only model.

## Data and actual scope

| Link | Source and measure | Actual project scope | Main limitation |
|---|---|---|---|
| Lunar–ENSO | Yasuda tide-year definition; NOAA PSL historical DJF Niño 3.4; NOAA Stahle SOI proxy sensitivity | SST: 1871–2015 (145 winters); proxy sensitivity: 1706–1866 | About 7.79 effective SST cycles; proxy is the same reconstruction used by Yasuda; post-2015 holdout is under one cycle |
| ENSO–rainfall | NOAA CPC RONI; DWD GPCC v2025 precipitation, 0.5° | GPCC monthly 1981-01–2026-08; global regional boxes and Pakistan boundary/regions | Coarse grid; boxes are approximate, not crop-area-weighted; regional tests are exploratory |
| Crops | FAOSTAT annual harvested production, area, and yield series | World and Pakistan crop series through 2024 | Annual aggregate timing and low counts of drought/flood years limit power |
| Global prices | World Bank Pink Sheet monthly benchmarks | Selected crop commodities and oil, through 2026-10 | USD benchmarks do not equal local consumer prices |
| Pakistan CPI | World Bank CPI series plus PBS monthly food CPI reporting | Food CPI index 2008-07–2026-10; source boundary in 2025-04 | Short overlap with rainfall; seven historical PBS item-annexure months unavailable |
| Macro controls | SBP exchange rate and policy-rate series, global commodity/oil series | Model-specific common monthly windows | Controls do not capture every fiscal, trade, conflict, subsidy, or market-structure shock |

Use `data/MANIFEST.md` for exact endpoints, transformations, raw-file provenance, and missingness. Do not call the World Bank/PBS splice a single unchanged raw series; explain the source transition and documented overlap check.

## Method

The project uses Python time-series analysis and preserves monthly and annual frequencies separately. It conducts descriptive analysis and decomposition; stationarity diagnostics; preregistered, serial-dependence-aware association tests; Benjamini–Hochberg false discovery rate adjustment by declared test family; seasonal and regional rainfall comparisons; annual crop-yield comparisons; lag and predictive-precedence analysis; and expanding-window forecast evaluation at 1, 3, 6, and 12 months. A Pakistan VAR/IRF analysis is retained only with its stability and residual diagnostics prominently reported. The existing model fails multivariate residual whiteness and normality diagnostics, so its IRFs/FEVD are exploratory and model-conditional, not causal.

For the lunar analysis, reproduce the stated tide-year bins, use phase-randomized surrogates and the registered multiple-test family, show the effective cycle count, and report the short holdout descriptively. Do not forecast ENSO from lunar phase. For inflation forecasts, compare identical time-ordered origins and horizons. Compare the climate-plus-controls SARIMAX both with seasonal-naive and SARIMA, then use a matched-origin controls-only SARIMAX ablation to estimate whether the climate block adds predictive value conditional on the included economic controls. Label the controls-only analysis post-hoc and exploratory; it was not preregistered.

## Results already obtained

The existing registered results show: (1) no support for the primary lunar six-bin SST contrast; (2) selected ENSO–rainfall associations varying by region and season, including a positive preceding-season association with Pakistan Rabi rainfall but no robust Kharif slopes or Pakistan drought-warning skill; (3) no crop-yield or international commodity-lag findings surviving the registered multiple-test correction; (4) bivariate lag associations with Pakistan food CPI that do not establish causal pass-through; and (5) climate-plus-controls SARIMAX improvement over seasonal-naive at 1, 3, and 6 months but no significant improvement over univariate SARIMA; and (6) a post-hoc, matched-origin controls-only comparison showing no significant incremental climate-block forecast gain at any horizon (all four confidence intervals include zero; smallest BH q = 0.258). Exact estimates and result IDs are in `report/report.md`, `report/story.md`, and `results/registry.json`.

## Limitations and claims discipline

The data do not support the headline claim “the Moon causes food inflation.” They do not establish a continuous mediation chain, quantify a national causal flood effect, or isolate the causal contribution of climate to inflation forecasts. Null tests are not proof of no effect: annual data, few independent episodes, coarse rainfall exposure, aggregation, and short CPI overlap limit power. The direct forecast ablation found no added predictive value in this sample; this does not establish that climate has no effect or that the result generalizes to other periods. Use “associated with,” “observed in this sample,” and “did not detect a robust association” where appropriate. Avoid “caused,” “drove,” “proved,” “impact” (unless describing cited external causal studies with their design), and “the macro factors dominate” when referring to the project's own diagnostically weak VAR.

Publishability is a possibility, not an established novelty claim. The defensible contribution is a reproducible multi-link audit with explicit null results and forecast comparisons. The literature review was targeted, not systematic; say “we did not identify in our targeted search” rather than “no previous study exists.”

## Verified research anchors

- Yasuda, I. (2018). Lunar nodal cycle and ENSO timing hypothesis. [Scientific Reports](https://doi.org/10.1038/s41598-018-33526-4).
- Ray, R. D. (2007). Limits in separating a weak nodal signal from broader decadal climate variability. [Journal of Climate](https://doi.org/10.1175/JCLI4193.1).
- Curtis, S. & Adler, R. (2008). Regionally varying ENSO–precipitation teleconnections. [Geography Compass](https://doi.org/10.1111/j.1749-8198.2008.00105.x).
- Adnan et al. (2016). Pakistan rainfall relationships with ENSO, NAO, and IOD. [Pakistan Journal of Meteorology record](https://psa.pastic.gov.pk/article/111732/influence-of-natural-forcing-phenomena-on-precipitation-of-pakistan).
- Iizumi et al. (2014). Crop-specific ENSO effects on global yields. [Nature Communications](https://doi.org/10.1038/ncomms4712).
- Kotz et al. (2024). Heat extremes and inflation using cross-country panel methods; this is broader climate evidence and not a direct validation of the project's ENSO chain. [Communications Earth & Environment](https://www.nature.com/articles/s43247-023-01173-x).
- WMO/GWP (2016). Standardized drought-index guidance. [Handbook](https://www.weather.gov/media/tbw/drought/WMO-GWP_Handbook_of_Drought_Indicators_and_Indices_2016.pdf).
