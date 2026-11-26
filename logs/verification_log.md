# Verification log

## Phase 0: setup and literature
- Checks run: `python -m pytest -q` (PASS, 2 tests); `python run_all.py --dry-run` (PASS, lists all 13 stages in order); `make test` (FAIL to start: command `make` is unavailable in this Windows environment); literature count audit (PASS, 13 verified sources, 2 expressly marked unverified and excluded from bibliography).
- Fixes made: added `src/` to the runner import path after the first dry-run failed with `ModuleNotFoundError`.
- Remaining issues: exact required `make test` gate cannot be satisfied until GNU make is available. No commit was made because Gate 0 has not passed.
- Result: BLOCKED. No data acquisition or modeling started.

## Phase 0: setup and literature (final gate)
- Checks run: `make test` (PASS, 2 tests); `python run_all.py --dry-run` (PASS, all 13 stages in proposal order); source audit (PASS, 13 verified records; 2 unverified items clearly excluded from `references.bib`).
- Fixes made: installed GNU Make 4.4.1 under the current user profile; disabled pytest's optional cache provider in the Makefile to avoid an unwritable cache warning; documented GNU Make prerequisite.
- Remaining issues: no Phase 0 blockers. Data-dependent stages remain gated until Phase 1 onward.
- Result: PASSED.

## Phase 1: data acquisition and manifest
- Plan: acquire and inventory source datasets, create source-specific parsers/contracts, verify period/shape/known episodes, and record blocked sources before any feature engineering.
- Checks run: parser smoke checks on NOAA RONI/ONI/monthly Niño 3.4, World Bank Pink Sheet and inflation workbook, PBS CPI chart and Oct 2026 item-price workbook, and FAOSTAT normalized crops; NetCDF schema/date inspection for Met Office HadSST4; `make test` (PASS, 6 tests); raw-file SHA-256 manifest generation.
- Fixes made: corrected PBS repeated-URL handling (the Feb 2024 archive pointer resolves to a PDF labeled March 2024); removed the false February duplicate after verifying its bytes matched March; fixed gzip magic validation; added a monthly HadSST4 Niño 3.4 area-mean parser; retained explicit missing observations in World Bank inflation data; corrected the Pink Sheet column-name contract test; changed Makefile targets to use the project virtual environment on Windows/macOS/Linux after the first test attempt selected a system Python without xarray.
- Results from source checks: RONI/ONI cover Jan 1950–Sep 2026; NOAA detrended Niño 3.4 covers Dec 1949–Oct 2026; Pink Sheet covers Jan 1960–Oct 2026 (802 months, 71 series); PBS chart covers Feb 2024–Oct 2026 (33 months); World Bank inflation monthly sheets end Mar 2025; FAOSTAT normalized crop table covers 1961–2024 (4,209,110 rows); HadSST4 proxy covers Jan 1850–Oct 2026 with 216 missing regional months retained.
- Remaining issues/blockers: CHIRPS v3 regional extraction has not been obtained; SBP series download is blocked by portal/API access in this environment; PBS archive index has nine missing/misassigned months (one duplicate URL plus eight HTTP 404s). Exact file contracts and URLs are in `DATA_BLOCKERS.md`. These prevent Gate 1, so no Phase 2 work began. A NetCDF extension emitted one binary-compatibility RuntimeWarning during pytest although all tests passed; it did not reproduce with RuntimeWarning treated as an error and needs environment review.
- Result: BLOCKED. No Phase 1 commit made because its gate did not pass.

## Phase 1: continued acquisition after user supplied files
- Checks run: focused Phase 1 source suite `pytest -q tests/test_phase1_sources.py` (PASS, 6 tests); parsed user-supplied SBP EasyData CSV and confirmed 194 event-date observations over three separate rate series, with Policy Target Rate records spanning 2015-05-25–2026-10-26; parsed user-supplied PBS February 2025 monthly SPI annex PDF and confirmed the month/title and 51 item rows; parsed official SBP FX workbook (838 monthly observations, 1957-01–2026-10); cross-checked its latest 70 monthly values against a third-party SBP-attributed copy (within rounding tolerance); loaded PBS-derived public repository inventory and checked monthly city-item coverage; regenerated raw SHA-256 manifest.
- Fixes made: added source-specific manifest entries for user files, official SBP FX, boundary archive and secondary-host validation files; distinguished policy decision dates from monthly frequency; updated blockers to accurately mark the acquired rate and FX data and the unacquired primary CPI series; removed an incomplete CHIRPS raster request artifact.
- Recovery checks: PBS alternative indexed path for December 2022 returned HTTP 404 on 2026-11-25. Public PBS-transcription repository lists the same broken source URLs and its monthly extracted item-price records cover 2025-07–2026-06 only; it does not recover missing months. No mirror values were substituted. The PBS February 2025 file user supplied matches the archive's expected month but does not fill the gaps.
- Remaining issues/blockers: official CHIRPS v3 regional monthly table is still not obtained; primary monthly Pakistan food CPI is incomplete beyond World Bank Mar 2025 and secondary hosted records are explicitly segregated; nine PBS item-price annexure months remain missing/misassigned. Direct pytest emitted a NumPy binary-compatibility RuntimeWarning on HadSST import and a pytest cache permission warning; all 6 tests passed. Phase 1 gate remains BLOCKED and no Phase 2 work began.
- Follow-up checks: `make test` (PASS, 9 tests; one NumPy binary-compatibility RuntimeWarning remains); `python run_all.py --dry-run` (PASS, all 13 stages in order); explicit Phase 1 missing-input contract test (PASS: reports required CHIRPS file and columns). First run of the new test failed only because its assertion assumed POSIX path separators; changed it to assert the portable filename and reran successfully. Manifest now records acquisition date, source, license note, units/frequency, date coverage, row/missingness, known quirks and raw SHA-256 for each raw file.

## Phase 1: official CHIRPS v3 regional extraction resumed
- Plan: use official monthly CHIRPS v3 COG HTTP range reads, retain lossless source-grid Pakistan windows in `data/raw/chirps_v3_pakistan/`, and compute Natural Earth area-weighted regional means only after acquisition.
- Checks run: HEAD checks for 1981-01, 2000-01, 2022-07, 2026-10 COG URLs (all HTTP 200); WMS-versus-COG pixel comparison on 2026-10 (WMS output was not value-equivalent and was rejected); COG cutout smoke acquisition for 1981-01 and 2026-10 (PASS, each 326×270); Pakistan/Natural Earth aggregate contract test (PASS, 8 regions, nonnegative rainfall, no missing grid pixels in the two tested months); targeted CHIRPS tests (2 PASS).
- Fixes made: replaced the obsolete manual CSV blocker with an official COG source URL template, added Pakistan boundary configuration, pinned rasterio/shapely/pyshp dependencies, added lossless COG-window downloader and Natural Earth area-weighted aggregation, and added an explicit raw-file gate.
- Remaining issues/blockers: only two of the 550 configured monthly Pakistan windows are currently acquired; full archive download is underway. Nine PBS annexure gaps remain, as does a primary monthly Pakistan food-CPI series beyond the World Bank March 2025 endpoint. No Phase 2 work has started.
- Result: IN PROGRESS; Gate 1 not passed.
- Result: BLOCKED. No Phase 1 commit made because its gate did not pass.

## Phase 1: archive recovery and full-suite recheck (2026-11-25)
- Checks run: `make test` (PASS, 10 tests; the existing NumPy binary-compatibility warning remains); `python run_all.py --dry-run` (PASS, all 13 stages in order); CHIRPS archive count check (123 of 550 configured windows present at the check); Wayback PDF-mimetype recovery check for seven archive links (no PDF snapshots; HTTP-200 captures were HTML soft-error pages).
- Fixes made: documented archive-recovery evidence and the live CHIRPS count in `DATA_BLOCKERS.md`.
- Remaining issues/blockers: CHIRPS acquisition is still running; primary monthly Pakistan food CPI beyond the World Bank March 2025 endpoint is not acquired; nine PBS CPI item-price annexure months remain unresolved. No Phase 2 work started.
- Result: IN PROGRESS; Gate 1 not passed.

## Phase 1: resilient CHIRPS resume and additional PBS recovery (2026-11-25)
- Checks run: validated all 183 saved CHIRPS TIFFs after interrupting the slow two-worker run (PASS: dimensions, EPSG:4326, one band, readable); resumed at six workers, observed no throughput improvement and stopped it; resumed at two workers. Latest archive count at this log update: 184/550. Focused CHIRPS tests (PASS, 2); AST syntax checks for the revised downloader and ingest stage (PASS); `git diff --check` (PASS apart from the expected CRLF conversion notice for the edited Markdown file).
- Fixes made: downloader now validates existing windows before skipping, repairs invalid partial files, rejects nonpositive worker counts, and includes month/source context in failures; ingest stage now wraps acquisition exceptions with the month and URL. A direct `py_compile` attempt could not create `__pycache__` in the restricted scripts folder; equivalent AST syntax checks passed without writing files.
- Recovery: official PBS alternate December 2022 monthly-review PDF URL was directly requested and returned HTTP 404 HTML; search-index text was not ingested as data. PBS annexure holes remain unresolved.
- Remaining issues/blockers at that checkpoint: CHIRPS official COG server was slow; primary monthly Pakistan food CPI beyond World Bank Mar 2025 and nine annexure months remain unresolved. The later source-timeout checkpoint below records the final safe stop. Phase 2 remains unstarted.
- Result at that checkpoint: IN PROGRESS; Gate 1 not passed.

## Phase 1: official source timeout and safe stop (2026-11-25)
- Checks run: direct official-host connectivity probe for the next COG (`.../chirps-v3.0.1996.03.cog`) timed out after 21 seconds with no TCP connection; local integrity scan passed for all 184 downloaded GeoTIFFs; regenerated `data/MANIFEST.md` and confirmed 184 CHIRPS rows; full suite earlier passed 10 tests and focused CHIRPS tests passed 2 tests.
- Fixes made: stopped the stalled downloader without deleting raw files; manifest now includes each of the 184 acquired monthly windows; documented exact source timeout and safe resume behavior.
- Remaining issues/blockers: 366 CHIRPS monthly windows not acquired because the official host is unreachable from this environment; PBS primary food CPI extension and nine annexure-month gaps remain. No Phase 2 work started.
- Result: BLOCKED; Gate 1 not passed.
- Gate recheck: `make test` (PASS, 10 tests; one existing NumPy binary-compatibility warning); `python run_all.py --dry-run` (PASS, all 13 stages in order); `git diff --check` (PASS with a line-ending conversion notice only).

## Phase 1: user-provided recovery scripts run (2026-11-25)
- Checks run: syntax/import checks passed for both root scripts; `download_chirps.py --test` attempted only 1996-03 and failed to connect to `data.chc.ucsb.edu`, saved no raster, and wrote the exact URL/error to `data/raw/chirps_v3_pakistan/chirps_log.csv`; `download_pbs.py` scanned 565 official document links, verified month text and saved the Jan/Feb 2023 51-item PBS PDFs, while seven months remained NOT FOUND; raw manifest regenerated with 184 CHIRPS records and the two new PBS PDF records.
- Fixes made: added source URLs, hashes, source coverage and terms notes for the two recovered PBS PDFs in `data/MANIFEST.md`; updated blockers to distinguish recovered months from the seven still absent.
- Remaining issues/blockers: CHIRPS remains 184/550 due host connection timeout; seven PBS annexure months remain unavailable; official monthly Pakistan food CPI after World Bank Mar 2025 is still missing. No Phase 2 work started.
- Result: BLOCKED; Gate 1 not passed.
- Gate recheck after these downloads: `make test` (PASS, 10 tests; one NumPy binary-compatibility warning); `python run_all.py --dry-run` (PASS, all 13 stages in order); `git diff --check` (PASS with line-ending conversion notice only).

## Phase 1: PBS monthly food CPI recovered; rainfall alternative evaluated (2026-11-25)
- Checks run: local PBS food-CPI CSV contract (PASS: 38 rows, 19 monthly dates from 2025-04 to 2026-10, two series, no missing cells/duplicate date-series keys, all rows have official URLs and base year); 19 corresponding PBS review documents present. GPCC DWD archive connectivity and one-month prototype (PASS: 2026-08 monthly global 0.5° NetCDF; official MD5 matches; 720 × 360 cells; units mm/month; 933 finite values within Pakistan bounding window). GPCC data and sidecar added to raw manifest. CHIRPS host still timed out on a one-month test.
- Fixes made: manifest generation now includes each PBS monthly review, the food-CPI extract, and GPCC prototype source URL, coverage, terms, and SHA256. Updated blocker and status notes to mark food-CPI extension recovered.
- Decisions pending: GPCC v2025 is a promising official replacement for inaccessible CHIRPS v3, but adoption changes the proposal's rainfall product and resolution. Do not proceed to Phase 2 until this decision is written in `DECISIONS.md` and the replacement loader/coverage contract is verified. Seven historical PBS item-price annexure months remain unavailable.
- Result: BLOCKED; Gate 1 not passed.
- Verification recheck: `make test` (PASS, 10 tests; one NumPy binary-compatibility warning); `python run_all.py --dry-run` (PASS, all stages listed); `git diff --check` (PASS with line-ending notice only).


## Phase 1: GPCC v2025 full acquisition, PBS food-CPI validation, and Gate 1 pass (2026-11-25)
- Commands run:
  - `D:\climate-domino\.venv\Scripts\python.exe D:\climate-domino\scripts\04_download_gpcc.py --workers 1` (PASS: 29 GPCC v2025 0.5° `.nc.gz` packages + 29 DWD MD5 sidecars covering `1981-01`–`2026-08`, `0.535 GiB`, all MD5 checksums verified).
  - `D:\climate-domino\.venv\Scripts\python.exe D:\climate-domino\scripts\02_build_manifest.py` (PASS: regenerated `data/MANIFEST.md` with SHA-256 and metadata for all raw files including 29 GPCC archives + 29 MD5 sidecars, 19 PBS monthly reviews, `pakistan_monthly_food_cpi.csv`, and 184 preserved CHIRPS windows).
  - `D:\climate-domino\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` (PASS: `11 passed, 2 warnings in 141.89s`; covers `test_gpcc_ingest_gate_and_regional_contract` across all 548 months × 8 regions and `test_pbs_monthly_food_cpi_extension_and_wb_overlap` against all 19 `.pdf`/`.docx` source reviews and `WorldBank-Inflation-data.xlsx` `2025-03` = `278.34`).
  - `D:\climate-domino\.venv\Scripts\python.exe D:\climate-domino\run_all.py --dry-run` (PASS: all 13 stages listed in order).
- Fixes made:
  - Configured `gpcc_v2025` in `configs/datasets.yaml`, implemented `src/climate_domino/data/sources/gpcc.py` (`precip` primary, `precip_infill` separate sensitivity field, `gauge`/`gauge_int` metadata preserved, Natural Earth `cos(lat)` area-weighted aggregation with `all_touched=True` fallback for Islamabad), and updated `pipelines/s01_ingest.py` to gate on GPCC v2025.
  - Added reproducible PBS Monthly Review extraction (`extract_pbs_monthly_review_food_cpi`, `parse_pbs_monthly_food_cpi_csv`) in `src/climate_domino/data/sources/pbs.py` and fixed `.docx` Table 1 column indexing offset (`cells[2:]` weight column).
  - Logged CHIRPS → GPCC source change (`2026-08` end date, `0.05°` → `0.5°` tradeoff) and omission of the 7 unavailable PBS item-price annexures (`2022-07`–`2022-12`, `2024-02`) in `DECISIONS.md` and `DATA_BLOCKERS.md`.
- Remaining issues: 7 historical PBS item-price annexure PDFs (`2022-07`–`2022-12`, `2024-02`) remain unavailable on `www.pbs.gov.pk` and are omitted from item-level analysis per `DECISIONS.md`; CHIRPS `data.chc.ucsb.edu` remains unreachable (184 existing windows preserved separately).
- Result: **PASSED (Gate 1)**. Phase 2 remains unstarted.

## Phase 2: cleaning, alignment, and feature engineering (2026-11-25)
- Commands run:
  - `D:\climate-domino\.venv\Scripts\python.exe D:\climate-domino\run_all.py --through s03_features --force` (PASS: executed `s01_ingest`, `s02_clean_align`, and `s03_features` cleanly).
  - `D:\climate-domino\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` (PASS: `15 passed, 2 warnings in 107.31s`, including 4 new Phase 2 contract tests in `tests/test_phase2_features.py`).
  - `D:\climate-domino\.venv\Scripts\python.exe D:\climate-domino\run_all.py --dry-run` (PASS: all 13 stages listed in order).
- Outputs built:
  - `data/interim/`: `gpcc_pakistan_monthly.csv` (`4,384` rows), `enso_monthly.csv` (`2,122` rows), `worldbank_commodities_monthly.csv` (`802` rows), `pakistan_macro_monthly.csv` (`838` rows, explicit `food_cpi_source` transition at `2025-04`, carry-forward `policy_rate_pct` from `2015-05`), `crops_annual.csv` (`2,304` rows, verified FAOSTAT item codes in `configs/crops.yaml`), `pakistan_floods_events.csv` (`46` rows).
  - `data/processed/`: `pakistan_rainfall_spi_monthly.csv` (`4,384` rows; 1981–2010 anomalies + WMO-GWP Gamma `spi_1`, `spi_3`, `spi_6`, `spi_12`), `crops_annual_features.csv` (`768` rows; causal 5-year trailing `yield_anom_pct`), `pakistan_monthly_panel.csv` (`550` rows, `1981-01-01`–`2026-10-01`, `60` columns including ENSO regimes, deterministic `18.613`-yr lunar nodal phase, commodities, FX, food CPI MoM/YoY/SA, policy rate, and flood indicator).
- Result: **PASSED (Gate 2)**. Phase 3 (pre-registered hypotheses) remains unstarted.

## Phase 2: Parquet deliverables and Gate 2 compliance (2026-11-25)
- Deliverables verified:
  - Installed `pyarrow==26.0.1` and updated `pyproject.toml` and `requirements.txt`.
  - Re-ran `s03_features` to generate the exact required Gate 2 Parquet master files:
    - `data/processed/monthly_master.parquet` (`287,966` bytes, `550` monthly rows `1981-01-01`–`2026-10-01`, `74` columns: national & provincial rainfall/SPI, ENSO regimes, deterministic 18.613-yr lunar nodal phase, global commodities, SBP FX, food CPI MoM/YoY/SA with explicit `food_cpi_source`, carry-forward `policy_rate_pct`, and flood events).
    - `data/processed/annual_master.parquet` (`27,713` bytes, `768` rows `1961`–`2024`: Pakistan & World crop production/yield/anomalies across 6 crops, joined with annual flood events, annual Pakistan rainfall totals, mean SPI-12, and mean annual RONI).
    - `data/processed/pakistan_rainfall_spi_monthly.parquet` (`400,037` bytes, `4,384` rows: 1981–2010 anomalies + WMO-GWP Gamma `spi_1`, `spi_3`, `spi_6`, `spi_12` for all 8 regions).
  - Cleaned up interim feature CSVs in `data/processed/` so only the declared Parquet deliverables reside there.
- Tests & Checks run:
  - `D:\climate-domino\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` (PASS: `15 passed, 2 warnings in 89.07s`).
  - `D:\climate-domino\.venv\Scripts\python.exe D:\climate-domino\run_all.py --dry-run` (PASS: all 13 stages in order).
- Result: **PASSED (Gate 2)**. The Parquet gate-contract gap is fully resolved. Phase 3 remains unstarted.


## Phase 2: missingness-contract completion (2026-11-25)
- Plan: strengthen the Gate 2 checks so all processed Parquet columns, expected missingness, and index/key contracts are checked against the data dictionary and artifacts.
- Checks run: focused Phase 2/3 tests initially exposed a test-helper assumption that all dictionary tables had six columns (FAIL); fixed the helper to identify the missingness field from each table header. Focused tests then passed (`6 passed`); final full suite passed (`17 passed, 2 warnings in 175.15s`). `run_all.py --dry-run` passed and listed all 13 stages. `git diff --check` passed.
- Fixes made: data dictionary now lists all 19 fields and observed missing-cell counts for `pakistan_rainfall_spi_monthly.parquet`; tests compare each documented missing count against all three processed Parquet artifacts, enforce monthly cadence, and enforce unique annual keys. The 2 warnings are the existing NumPy binary-compatibility runtime warning and rasterio affine deprecation warning.
- Result: **PASSED (Phase 2 follow-up gate)**.


## Phase 3: preregistered hypotheses (2026-11-25)
- Plan: register the project hypotheses, exact primary outcomes/tests, expected directions, lag windows, multiplicity families, and analysis exclusions before running confirmatory hypothesis analyses.
- Checks run: `HYPOTHESES.md` committed first at `8e9fb7dce3017a97a9557dac0b121021f9bb05fc` (`gate-3: preregister analysis hypotheses`). The preregistration integrity test passed; the full suite passed (`17 passed, 2 warnings in 175.15s`); ordered pipeline dry-run passed.
- Fixes made: registered H1–H11, including the Pakistan priority chain, controls and forecast leakage constraints, regional/global comparisons, structural breaks, multiple-testing families, and supplementary lunar replication.
- Results boundary: no confirmatory association, causality/precedence, or forecast hypothesis tests have been run; this gate only establishes the pre-analysis registration.
- Result: **PASSED (Gate 3)**. Phase 4 remains unstarted.

## Phase 4: EDA and decomposition (2026-11-26)
- Plan: summarize and visualize the validated monthly and annual datasets; inspect configured extrema; compute seasonal ENSO composites descriptively; produce STL decompositions without imputing gaps; register every EDA table and figure.
- Checks run: `D:\climate-domino\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` (PASS: 21 passed, 2 existing warnings); `D:\climate-domino\.venv\Scripts\python.exe run_all.py --dry-run` (PASS: all 13 stages listed in order); `D:\climate-domino\.venv\Scripts\python.exe run_all.py --through s04_eda` (PASS: prerequisites and EDA stage verified/skipped from current input fingerprints); `git diff --check` (PASS); figure outputs and metadata visually inspected.
- Outputs: six EDA tables (`T-EDA-01`–`T-EDA-06`) and ten 300-dpi figures (`F-EDA-01`–`F-EDA-10`) registered in `results/registry.json`. Includes unit/frequency-aware summaries, rainfall season profiles and SPI heatmap, preceding-season RONI composites for Pakistan Kharif/Rabi, descriptive correlations, extremum review, and STL decompositions for food-CPI inflation and rainfall.
- Descriptive observations only: Pakistan rainfall-anomaly and SPI-3 maxima occur in configured flood month 2022-08; maximum observed Pakistan food-CPI YoY in the analyzed panel is 48.65% in 2023-05. These checks flag observations for review and do not establish climate effects.
- Fixes: corrected the data dictionary's SPI range to include the observed maximum (3.719); added EDA configuration, source/takeaway figure notes, registry fingerprint invalidation, reproducible tables/figures, and tests for decomposition gaps and output contracts.
- Result: **PASSED (Gate 4)**. Two pre-existing runtime warnings remain (NumPy binary compatibility and rasterio affine deprecation). Phase 5 is unstarted; no confirmatory association or Granger tests have been run.

## Phase 4 follow-up: resolve runtime warnings (2026-11-26)
- Issue: the Phase 4 full suite had reported a NumPy/netCDF4 binary-compatibility RuntimeWarning and a Rasterio affine PendingDeprecationWarning.
- Fixes: pinned `netCDF4==1.7.5.1` (from 1.7.3) and direct dependency `affine==2.4.0`; GPCC now constructs its north-up affine transform directly rather than calling the deprecated `from_origin` multiplication path. Raw data were not changed.
- Verification: focused HadISST and GPCC tests passed (`2 passed`, no warnings); the final full suite passed (`26 passed`, no warnings).
- Result: both Phase 4 warnings resolved.

## Phase 5: stationarity, lag, and predictive-precedence diagnostics (2026-11-26)
- Plan: run ADF and KPSS diagnostics on configured Pakistan-chain variables; document contradictory/inconclusive tests and the transform used; compute prewhitened 0–24-month cross-correlations with approximate confidence bands and within-link BH-FDR; run configured circular-shift placebos; test five configured link pairs for Granger predictive precedence using AIC as primary and BIC as sensitivity, with BH-FDR.
- Checks run: focused Phase 5 tests passed (`5 passed`); full suite passed (`26 passed, no warnings`); `run_all.py --through s05_stationarity_lag_granger` passed and then skipped the verified stage; `run_all.py --dry-run` listed all 13 stages; `git diff --check` passed.
- Outputs registered: `T-ST-01` (10-series stationarity diagnostics), `T-LAG-01` (125 lag tests: five link families × 25 lags), `T-LAG-02` (15 descriptive shift placebos), `T-LAG-03` (five peak-lag summaries), and `T-GR-01` (five links, AIC/BIC results). Actual source dates vary by series; stationarity table records endpoints, e.g. RONI 1981-01–2026-09, rainfall anomaly 1981-01–2026-08, food CPI YoY 2009-07–2026-10, and policy rate 2015-05–2026-10.
- Results, without causal interpretation: RONI → rainfall had no significant CCF lag after within-link FDR (peak lag 12, r=-0.109, adjusted p=0.315); its AIC/BIC Granger p-values were 0.814/0.521. The primary AIC Granger family had no link surviving BH-FDR (five tests). SPI-3 → food CPI was nominal under AIC (p=0.022) but not after BH-FDR (adjusted p=0.111). BIC sensitivity tests for world wheat/rice YoY → food CPI survived BH-FDR (adjusted p=0.019/0.022); their AIC-primary tests did not. Several cross-correlation peak summaries passed within-link BH thresholds, but their p-values and confidence bands are approximate and descriptive circular shifts sometimes produced larger peaks, so these are fragile lag associations requiring robustness work. Food CPI → policy rate did not survive the primary AIC Granger family after adjustment.
- Fixes: added typed/pure stationarity, BH-FDR, prewhitened CCF and bivariate Granger utilities; built the stage outputs, result registry entries, reproducible settings, runner and tests; corrected API compatibility and the post-run file-contract check during staged validation.
- Limitations: the stationarity diagnostics disagree for some series; the primary transform is recorded per series and ambiguous/nonstationary cases use first differences. Bivariate Granger models do not condition on the full project control set and are predictive-precedence tests only. CCF confidence bands and p-values use approximate independent-residual formulas after prewhitening; placebo outputs are diagnostics, not inferential p-values. No causal claim is supported.
- Result: **PASSED (Gate 5)**. Phase 6 remains unstarted.

## Phase 7: Pakistan case-study modules (2026-11-26)
- Plan: implement the pre-registered Pakistan seasonal ENSO/rainfall tests (H1–H3), regional SPI-3 drought episodes including 1998–2002, episode-based drought/wet-rainfall warning tables (H4), annual yield comparisons by drought/flood/annual-mean ENSO, and event-centered CPI benchmarks around configured flood months. Use only processed source artifacts; preserve small-sample and source-coverage limits.
- Checks run:
  - `tests/test_phase7_pakistan.py`: PASS (`2 passed`), covering configured seasonal predictor/outcome windows and missing-month drought episode boundaries.
  - Full suite: PASS (`33 passed in 77.18s`, no warnings).
  - `run_all.py --dry-run`: PASS; all 13 stages listed in order.
  - `run_all.py --through s07_pakistan_modules`: PASS; s01–s06 verified and skipped, s07 output contract passed.
  - Phase 7 post-run check: PASS; all 10 registered tables and 3 300-dpi figures exist, table keys and FDR-family count checks pass, and registry fingerprint matches current inputs/configuration.
- Outputs: ten tables `T-PAK-01`–`T-PAK-10`, three figures `F-PAK-01`–`F-PAK-03`, and scalar `S-PAK-01`; registry updated. Pakistan monthly processed inputs include PBS/World Bank CPI through `2026-10`, GPCC rainfall/SPI through `2026-08`; annual FAOSTAT yield coverage ends `2024`.
- Findings (association language only):
  - Preceding RONI seasonal slopes: 5 of 16 region-season tests pass BH-FDR at q=0.05; 3 of 8 season-interaction tests pass BH-FDR. This suggests heterogeneous associations, not a uniform Pakistan response.
  - ENSO El Niño/La Niña mirror contrasts: 0 of 16 pass BH-FDR. Regional-slope heterogeneity omnibus: Rabi q=0.0097 and Kharif q=0.5966; clustered covariance rank is 6 of 7 planned restrictions, so report the Rabi result cautiously. Region-specific slope p-values use BH correction across 16 region-season tests.
  - Pakistan drought-event extraction returns 351 region-episodes at SPI-3 ≤ -1 from `1981-06` to `2026-02`, including 51 episode records overlapping 1998–2002. ENSO early-warning comparisons have 0 of 8 BH-adjusted tests below 0.05. Annual crop comparisons also have 0 of 18 adjusted tests below 0.05; drought-year n=4 and flood-year n=2 per crop, so these are low-power/descriptive.
  - Flood CPI comparisons are seasonal-naive benchmarks, not causal counterfactual effects. The 2010 event has only one pre-event seasonal-naive residual and no estimable uncertainty interval. Later event windows are available but co-shocks remain uncontrolled.
- Fixes made: corrected t-test confidence interval parsing; corrected regional design matrix row alignment; replaced an over-counted seasonal ENSO episode key with contiguous phase-episode identifiers; used rank-aware clustered-covariance omnibus inference and reported its effective degrees of freedom; added BH correction to regional slope follow-ups; included the first fully observed Kharif season (1981).
- Remaining issues: item-level PBS pass-through tests cannot be done for missing historical annexures and are not claimed. Warning episodes can have overlapping future rainfall windows. 2025 flood event label is a documented monsoon event indicator, not a single hydrological flood definition. Crop and 2010 counterfactual uncertainty is constrained by short event histories. The global module, forecasting, lunar, story, dashboard, and final report remain incomplete.
- Result: **PASSED (Gate 7 with small-sample and benchmark limitations documented).**

## Phase 6: Pakistan VAR and impulse responses (2026-11-26)
- Plan: validate a headline-CPI model series from existing World Bank/PBS inputs; align the core Pakistan monthly chain without filling gaps; select stationary transformations and VAR order by AIC with BIC sensitivity; diagnose stability, residual whiteness, and normality; compute orthogonalized and generalized IRFs with block-bootstrap intervals, FEVD, and ordering sensitivity.
- Checks run: `D:\climate-domino\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` (PASS: 31 passed, no warnings); focused Phase 6 tests (PASS: 5 passed); `run_all.py --through s06_var_irf` (PASS, stage subsequently verified/skipped); `run_all.py --dry-run` (PASS, all 13 stages); `git diff --check` (PASS); both IRF figures visually inspected and their PNG DPI/source/takeaway metadata checked.
- Headline CPI preparation: World Bank headline CPI index ends 2025-03; PBS reported headline CPI YoY extends 2024-02–2026-10. Derive World Bank index YoY through 2025-03, then use PBS YoY from 2025-04. The 14-month overlap has mean absolute difference 0.0318 percentage points and maximum absolute difference 0.1112 percentage points, below the configured 0.25-point tolerance. No index rebasing, extrapolation, or missing-value fill was used. Details are recorded in `DECISIONS.md` and `T-VAR-04`.
- Model/sample: complete monthly common coverage is 2015-05–2026-08 before first-difference transformations; the transformed model matrix contains 135 monthly rows (2015-06–2026-08). The seven-variable AIC-primary VAR uses six lags and 129 residual observations; the BIC sensitivity uses one lag and 134 observations. All three evaluated specifications (AIC, BIC, exploratory FX/oil-as-exogenous) are stable. The global VAR was not estimable because the processed data lack a global aggregate rainfall series aligned to global inflation; this conditional omission is documented in `DECISIONS.md`.
- Diagnostics: the AIC model rejects multivariate residual whiteness (12-lag portmanteau p=3.69e-10) and residual normality (p=1.02e-17). The BIC model also rejects both (p=3.04e-25 and 2.40e-173). The explicitly exploratory controls-as-exogenous model still rejects whiteness (p=8.46e-06) and normality (p=1.85e-13). The AIC model's RONI equation also shows residual autocorrelation after BH-FDR across 19 equation checks (adjusted p=0.029). These failures are retained and limit interpretation; the model was not tuned to obtain favorable diagnostics. IRF intervals use 250 configured circular 12-month moving-block residual draws; 249 stable draws were retained and one unstable draw excluded.
- IRF/FEVD: both orthogonalized and generalized RONI responses to rainfall anomaly, food CPI inflation, headline CPI inflation, and policy-rate changes have 95% block-bootstrap intervals crossing zero at all 13 horizons (0–12 months). At 12 months the response signs for these four series agree across the baseline and two alternative Cholesky orderings, while impact responses are ordering-sensitive. This is no clear evidence of downstream RONI response in this model, not evidence of no relationship in general. FEVD shares sum to one for all response series at horizons 1–12.
- Outputs registered: ten tables (`T-VAR-01`–`T-VAR-06`, `T-IRF-01`–`T-IRF-03`, `T-FEVD-01`), two 300-dpi figures (`F-IRF-01`, `F-IRF-02`), and the fitted AIC model (`S-VAR-01`) in `results/registry.json`.
- Fixes: added common-sample stationarity transforms and explicit monthly frequency metadata; corrected FEVD axis indexing; used a reproducible circular moving-block bootstrap; added the headline CPI overlap check, equation-level residual diagnostics with BH-FDR, results registry contracts, and pipeline tests.
- Limitations: short common macro sample (about 11 years), strong residual autocorrelation and non-normality, a six-lag AIC model with many parameters, CPI-source splice, and order-sensitive impact responses. Bootstrap intervals and IRFs are conditional on this model and do not identify causal effects. The global VAR is deferred for lack of a processed global rainfall aggregate.
- Result: **PASSED (Gate 6 with material diagnostic limitations documented)**. Phase 7 remains unstarted.
