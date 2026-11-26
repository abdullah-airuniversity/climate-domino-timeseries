# Phase status

| Phase | Status | Gate note |
|---|---|---|
| 0 Setup and literature | passed | 13 verified sources recorded; skeleton tests and ordered dry-run pass; gate-N commit recorded in Git. |
| 1 Data acquisition and manifest | passed | GPCC v2025 0.5° rainfall (`1981-01`–`2026-08`, 29 `.nc.gz` + MD5 sidecars) acquired and verified; 184 CHIRPS v3 windows preserved separately. Official PBS monthly reviews and `pakistan_monthly_food_cpi.csv` (`2025-04`–`2026-10`, Base `2015-16=100`) validated against source files and World Bank `2025-03` boundary. Scope decisions logged in `DECISIONS.md`; `data/MANIFEST.md` regenerated; `pytest` and `run_all.py --dry-run` pass. |
| 2 Cleaning, alignment, features | passed | `s02_clean_align` and `s03_features` built all 6 interim tables and the required Gate 2 Parquet master files (`data/processed/monthly_master.parquet` [550 rows, 74 columns] and `data/processed/annual_master.parquet` [768 rows]). Canonical data dictionary at `docs/DATA_DICTIONARY.md` documents every column and missing count for the monthly, annual, and regional rainfall/SPI Parquet artifacts; automated checks compare those counts with the files, verify monthly cadence and annual keys, and check the causal crop baseline. Full suite: 17 passed (2 existing warnings); ordered dry-run passes. Phase 3 hypotheses were pre-registered and committed as `8e9fb7dce3017a97a9557dac0b121021f9bb05fc` before the preregistration integrity test; no hypothesis outcome tests have been run. |
| 3 Pre-registered hypotheses | passed | `HYPOTHESES.md` covers H1–H11 with outcomes, tests, directions, windows, multiplicity rules, and exclusions; preregistration commit `8e9fb7dce3017a97a9557dac0b121021f9bb05fc` precedes integrity/full-suite verification. No confirmatory hypothesis analysis has been run. |
| 4 EDA and decomposition | passed | Six registered tables and ten 300-dpi figures; configured outlier review, seasonal descriptive composites, and STL decompositions. The two original runtime warnings were fixed during Phase 5 prep; the latest full suite passed without warnings. |
| 5 Stationarity, lag and association analysis | passed | ADF/KPSS for 10 variables; 125 prewhitened lag tests with per-link BH-FDR; 15 circular-shift diagnostics; five AIC-primary/BIC-sensitivity Granger links. Full suite 26 passed without warnings. Association and Granger limitations are documented in the verification log. |
| 6 VAR and impulse response | passed | Pakistan 7-variable VAR, AIC/BIC selection, stability checks, residual diagnostics, orthogonalized/generalized IRFs with 12-month moving-block bootstrap, FEVD, and two ordering sensitivities are registered. 31 tests pass without warnings. Residual whiteness/normality are rejected and documented as material interpretation limits; global VAR unavailable for lack of aligned global rainfall. |
| 7 Pakistan modules | passed | Seasonal ENSO/rainfall analysis, SPI-3 drought episodes, ENSO warning contingency, annual crop comparisons, and flood CPI benchmark event studies are registered. Full suite 33 passed; ordered prerequisites and s07 contract passed. Limitations are recorded in DECISIONS.md and the verification log. Gate-7 commit created. |
| 8 Global module | not started |  |
| 9 Forecasting | not started |  |
| 10 Lunar analysis | not started |  |
| 11 Story and insights | not started |  |
| 12 Dashboard | not started |  |
| 13 Report and final audit | not started |  |
