# Data Dictionary

This document provides the canonical schema, source attribution, definition, units, valid ranges, missingness documentation, and leakage-prevention guarantees for the project's processed datasets.

Last updated: 2026-11-25 (column definitions/missingness cross-checked; SPI display range updated after Phase 4 extremum review).

---

## 1. `data/processed/monthly_master.parquet`

* **Coverage:** Monthly, `1981-01-01` to `2026-10-01` (`550` observations).
* **Primary Key:** `date` (Timestamp at first of month, e.g. `1981-01-01`).
* **Format:** Apache Parquet (Snappy compression, `pyarrow` engine).

### Leakage-Prevention Architecture
* **Strict Causal Lagging:** All climate anomalies, SPI indices, and macro changes are strictly backward-looking or contemporaneously observed within the calendar month.
* **Rolling Climatology & Returns:** SPI and rainfall anomalies are benchmarked against the historical `1981–2010` WMO base period. Commodity and FX returns use strict backward differences (`t` vs `t-1` or `t` vs `t-12`).
* **No Future Peeking:** Seasonal adjustments of food CPI use an expanding historical calendar-month mean with a minimum observation floor (`s.shift(1).expanding()`).
* **Explicit Source Provenance:** `food_cpi_source` distinguishes `WorldBank_fcpi_m` (pre-2025-04) from `PBS_Monthly_Review_NCPI` (2025-04 onwards).

### Columns & Fields

| Column | Type | Unit | Range / Values | Missingness & Explanation | Description & Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `date` | `datetime64[ns]` | ISO date | `1981-01-01` to `2026-10-01` | 0 (0.0%) | First day of observation month. |
| `food_cpi_index` | `float64` | Index (2015-16=100) | `[40.0, 350.0]` | 330 (60.0%) | Pakistan Food CPI Index. Available 2008-07 to 2026-10; missing 1981–2008-06 by source design. Sources: World Bank (`fcpi_m`) and PBS Table 1. |
| `food_cpi_source` | `object` | Categorical | `WorldBank_fcpi_m`, `PBS_Monthly_Review_NCPI` | 330 (60.0%) | Explicit provenance tag tracking source boundary. Missing prior to 2008-07. |
| `food_cpi_mom_pct` | `float64` | % MoM | `[-15.0, 20.0]` | 331 (60.2%) | Month-on-month log return of Food CPI: $100 \times \ln(P_t / P_{t-1})$. Missing prior to 2008-08. |
| `food_cpi_yoy_pct` | `float64` | % YoY | `[-15.0, 60.0]` | 342 (62.2%) | Year-on-year percentage change of Food CPI. Spliced seamlessly with official PBS YoY reports. Missing prior to 2009-07. |
| `food_cpi_sa_mom_pct` | `float64` | % MoM (SA) | `[-15.0, 20.0]` | 367 (66.7%) | Seasonally adjusted Food CPI MoM return using expanding causal historical calendar-month mean. |
| `wb_headline_cpi_index` | `float64` | Index | Positive | 349 (63.5%) | World Bank Pakistan Headline CPI Index (2008-07 to 2025-03). |
| `wb_food_cpi_index` | `float64` | Index (2015-16=100) | Positive | 349 (63.5%) | World Bank Pakistan Food CPI Index (`fcpi_m`) (2008-07 to 2025-03). |
| `pbs_food_cpi_index` | `float64` | Index (2015-16=100) | Positive | 531 (96.5%) | PBS official Monthly Review food index extension (2025-04 to 2026-10; 19 months). |
| `pbs_food_cpi_yoy_pct` | `float64` | % YoY | Positive / Negative | 531 (96.5%) | PBS official Monthly Review food YoY inflation (2025-04 to 2026-10; 19 months). |
| `pbs_headline_mom_pct` | `float64` | % MoM | Positive / Negative | 517 (94.0%) | PBS official headline CPI MoM change from price-statistics portal (2024-02 to 2026-10). |
| `pbs_headline_yoy_pct` | `float64` | % YoY | Positive / Negative | 517 (94.0%) | PBS official headline CPI YoY change from price-statistics portal (2024-02 to 2026-10). |
| `pkr_per_usd` | `float64` | PKR / USD | `[9.9, 320.0]` | 0 (0.0%) | Official State Bank of Pakistan monthly average interbank exchange rate (SBP `IBF_Arch.xls`). Complete. |
| `pkr_per_usd_mom_pct` | `float64` | % MoM | `[-15.0, 25.0]` | 0 (0.0%) | Month-on-month percentage change in PKR/USD rate. |
| `pkr_per_usd_yoy_pct` | `float64` | % YoY | `[-20.0, 70.0]` | 0 (0.0%) | Year-on-year percentage change in PKR/USD rate. |
| `policy_rate_pct` | `float64` | % per annum | `[5.75, 23.0]` | 412 (74.9%) | State Bank of Pakistan policy target rate (`SBPOL0030`). Carried forward from first target rate decision (2015-05-25); NaN prior to May 2015 by institutional design. |
| `policy_rate_changed` | `bool` | Flag | `True`, `False` | 0 (0.0%) | Indicator indicating whether SBP revised the target rate in that month. |
| `wheat_usd_mt` | `float64` | USD / metric ton | `[80.0, 550.0]` | 0 (0.0%) | World Bank Pink Sheet Wheat US SRW monthly price. Complete. |
| `rice_usd_mt` | `float64` | USD / metric ton | `[150.0, 1100.0]` | 0 (0.0%) | World Bank Pink Sheet Rice Thai 5% monthly price. Complete. |
| `maize_usd_mt` | `float64` | USD / metric ton | `[60.0, 400.0]` | 0 (0.0%) | World Bank Pink Sheet Maize monthly price. Complete. |
| `soybeans_usd_mt` | `float64` | USD / metric ton | `[150.0, 700.0]` | 0 (0.0%) | World Bank Pink Sheet Soybeans monthly price. Complete. |
| `sugar_usd_kg` | `float64` | USD / kg | `[0.10, 0.90]` | 0 (0.0%) | World Bank Pink Sheet Sugar world monthly price. Complete. |
| `brent_oil_usd_bbl` | `float64` | USD / barrel | `[9.0, 150.0]` | 0 (0.0%) | World Bank Pink Sheet Crude oil Brent monthly price. Complete. |
| `wheat_mom_pct`, `rice_mom_pct`, `maize_mom_pct`, `soybeans_mom_pct`, `sugar_mom_pct`, `brent_oil_mom_pct` | `float64` | % MoM | Realistic returns | 0 (0.0%) | Month-on-month log price returns for respective commodities. |
| `wheat_yoy_pct`, `rice_yoy_pct`, `maize_yoy_pct`, `soybeans_yoy_pct`, `sugar_yoy_pct`, `brent_oil_yoy_pct` | `float64` | % YoY | Realistic YoY | 0 (0.0%) | Year-on-year percentage returns for respective commodities. |
| `roni` | `float64` | °C anomaly | `[-2.5, 3.0]` | 1 (0.2%) | NOAA CPC Relative Oceanic Niño Index (RONI): centered 3-month relative Niño 3.4 anomaly with the tropical-mean SST anomaly removed; values are indexed by season-center month. Adopted by NOAA CPC in February 2026. 2026-10 missing in the acquired file. |
| `oni` | `float64` | °C anomaly | `[-2.5, 3.0]` | 1 (0.2%) | NOAA CPC Operational Oceanic Niño Index. 2026-10 missing due to latency. |
| `nino34` | `float64` | °C anomaly | `[-3.0, 3.5]` | 0 (0.0%) | NOAA CPC monthly detrended Niño 3.4 SST anomaly. Complete through 2026-10. |
| `nino34_hadsst` | `float64` | °C anomaly | `[-3.0, 3.5]` | 0 (0.0%) | UK Met Office HadSST4 monthly Niño 3.4 SST anomaly. Complete through 2026-10. |
| `enso_phase` | `object` | Categorical | `El_Nino`, `La_Nina`, `Neutral` | 0 (0.0%) | Project-defined phase label: season-centered RONI at or above +0.5°C or at or below −0.5°C for at least five consecutive indexed seasons; otherwise Neutral. This project rule is not represented as NOAA's official episode classification. |
| `roni_3m_change` | `float64` | °C change | `[-2.0, 2.0]` | 1 (0.2%) | 3-month momentum departure in RONI ($roni_t - roni_{t-3}$). |
| `lunar_nodal_year` | `float64` | Years | `[0.0, 18.613)` | 0 (0.0%) | Elapsed progress through the 18.613-year astronomical lunar nodal tide cycle relative to June 2006 major standstill. |
| `lunar_sin`, `lunar_cos` | `float64` | Component | `[-1.0, 1.0]` | 0 (0.0%) | Orthogonal harmonic trigonometric basis components ($\sin, \cos$ of $2\pi \times \text{lunar\_nodal\_year} / 18.613$). |
| `rainfall_mm` | `float64` | mm / month | `[0.0, 300.0]` | 2 (0.4%) | Pakistan nationwide area-weighted monthly rainfall from GPCC v2025 0.5° grid. Missing 2026-09 and 2026-10 due to GPCC 2-month release latency. |
| `rainfall_infill_mm` | `float64` | mm / month | `[0.0, 300.0]` | 2 (0.4%) | GPCC v2025 station-infilled rainfall field, retained strictly for sensitivity analysis. Missing 2026-09/10. |
| `gauge_mean`, `gauge_sum` | `float64` | Count | $\ge 0$ | 2 (0.4%) | Mean and total operating rainfall gauge counts in Pakistan cells per month. |
| `n_valid_cells`, `n_region_cells`, `missing_pct` | `float64` | Cells / % | Specific | 2 (0.4%) | Number of valid grid cells (321 center cells), total cells, and missing percentage. |
| `rain_clim_mm` | `float64` | mm / month | Positive | 2 (0.4%) | 1981–2010 calendar-month climatological baseline rainfall. |
| `rain_anom_mm` | `float64` | mm departure | `[-150.0, 200.0]` | 2 (0.4%) | Monthly rainfall anomaly relative to 1981–2010 climatology. |
| `rain_anom_pct` | `float64` | % departure | `[-100.0, 400.0]` | 2 (0.4%) | Monthly percentage departure from climatology. |
| `rain_infill_anom_mm` | `float64` | mm departure | `[-150.0, 200.0]` | 2 (0.4%) | Infill rainfall departure from 1981–2010 infill climatology. |
| `spi_1`, `spi_3`, `spi_6`, `spi_12` | `float64` | Standard deviations | `[-4.0, 4.0]` | 2, 4, 7, 13 | WMO-GWP Standardized Precipitation Index fitted with two-parameter Thom Gamma distribution over 1981–2010 base period. Initial months missing due to rolling window burn-in. |
| `rain_mm_punjab` | `float64` | mm / month | ≥ 0 | 2 (0.4%) | Monthly area-weighted rainfall for Punjab province (GPCC v2025 0.5°). |
| `rain_mm_sindh` | `float64` | mm / month | ≥ 0 | 2 (0.4%) | Monthly area-weighted rainfall for Sindh province (GPCC v2025 0.5°). |
| `rain_mm_balochistan` | `float64` | mm / month | ≥ 0 | 2 (0.4%) | Monthly area-weighted rainfall for Balochistan province (GPCC v2025 0.5°). |
| `rain_mm_khyber_pakhtunkhwa` | `float64` | mm / month | ≥ 0 | 2 (0.4%) | Monthly area-weighted rainfall for Khyber Pakhtunkhwa province (GPCC v2025 0.5°). |
| `rain_mm_gilgit_baltistan` | `float64` | mm / month | ≥ 0 | 2 (0.4%) | Monthly area-weighted rainfall for Gilgit-Baltistan territory (GPCC v2025 0.5°). |
| `rain_mm_azad_kashmir` | `float64` | mm / month | ≥ 0 | 2 (0.4%) | Monthly area-weighted rainfall for Azad Kashmir territory (GPCC v2025 0.5°). |
| `rain_mm_islamabad` | `float64` | mm / month | ≥ 0 | 2 (0.4%) | Monthly area-weighted rainfall for Islamabad Capital Territory (GPCC v2025 0.5°). |
| `spi_3_punjab` | `float64` | Standard deviations | `[-4.0, 4.0]` | 4 (0.7%) | 3-month SPI for Punjab province, fitted over 1981–2010 base period. |
| `spi_3_sindh` | `float64` | Standard deviations | `[-4.0, 4.0]` | 4 (0.7%) | 3-month SPI for Sindh province, fitted over 1981–2010 base period. |
| `spi_3_balochistan` | `float64` | Standard deviations | `[-4.0, 4.0]` | 4 (0.7%) | 3-month SPI for Balochistan province, fitted over 1981–2010 base period. |
| `spi_3_khyber_pakhtunkhwa` | `float64` | Standard deviations | `[-4.0, 4.0]` | 4 (0.7%) | 3-month SPI for Khyber Pakhtunkhwa province, fitted over 1981–2010 base period. |
| `spi_3_gilgit_baltistan` | `float64` | Standard deviations | `[-4.0, 4.0]` | 4 (0.7%) | 3-month SPI for Gilgit-Baltistan territory, fitted over 1981–2010 base period. |
| `spi_3_azad_kashmir` | `float64` | Standard deviations | `[-4.0, 4.0]` | 4 (0.7%) | 3-month SPI for Azad Kashmir territory, fitted over 1981–2010 base period. |
| `spi_3_islamabad` | `float64` | Standard deviations | `[-4.0, 4.0]` | 4 (0.7%) | 3-month SPI for Islamabad Capital Territory, fitted over 1981–2010 base period. |
| `flood_dummy` | `float64` | Indicator | `0.0`, `1.0` | 504 (91.6%) | Monthly indicator for major historical flood events: `1.0` during August 2010, August 2022, and August 2025; `0.0` for all other August months; NaN outside monsoon flood event windows. |

---

## 2. `data/processed/annual_master.parquet`

* **Coverage:** Annual, `1961` to `2024` (`768` observations across 2 areas × 6 crops × 3 elements + summaries).
* **Primary Key:** `(area, crop, element, year)`.
* **Format:** Apache Parquet (Snappy compression, `pyarrow` engine).

### Columns & Fields

| Column | Type | Unit | Range / Values | Missingness & Explanation | Description & Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `year` | `int64` | Calendar year | `1961` to `2024` | 0 (0.0%) | Crop reporting calendar year. |
| `area` | `object` | Category | `Pakistan`, `World` | 0 (0.0%) | Geographic reporting domain. |
| `crop` | `object` | Category | `wheat`, `rice`, `maize`, `soybean`, `sugarcane`, `cotton` | 0 (0.0%) | Standardized crop name matching `configs/crops.yaml`. |
| `faostat_item_code` | `int64` | Integer | Valid FAO codes | 0 (0.0%) | Verified FAOSTAT QCL item code (15, 27, 56, 156, 236, 328). |
| `faostat_item_name` | `object` | String | Valid FAO names | 0 (0.0%) | Official FAOSTAT item descriptor. |
| `element` | `object` | Category | `Area harvested`, `Yield`, `Production` | 0 (0.0%) | Agricultural production metric from FAOSTAT. |
| `unit` | `object` | String | `ha`, `100 g/ha`, `t` | 0 (0.0%) | Measurement unit reported by FAOSTAT. |
| `value` | `float64` | Metric value | Positive | 0 (0.0%) | Reported value of element. |
| `yield_baseline_5y` | `float64` | Metric value | Positive | 36 (4.7%) | Strictly backward-looking 5-year trailing mean yield ($\text{shift}(1).\text{rolling}(5)$). Missing during first 3 years of series (1961–1963) by causal design. |
| `yield_anom_pct` | `float64` | % departure | `[-60.0, 60.0]` | 36 (4.7%) | Causal yield anomaly percentage relative to 5-year trailing baseline. |
| `flood_dummy` | `float64` | Binary | `0.0`, `1.0` | 240 (31.2%) | Annual major flood dummy (1 for 2010, 2022, 2025; 0 for 1981–2026). Missing pre-1981. |
| `event_name` | `object` | String | Flood names | 240 (31.2%) | Description of documented flood events. Missing pre-1981. |
| `pakistan_annual_rain_mm` | `float64` | mm / year | `[100.0, 600.0]` | 240 (31.2%) | Annual total Pakistan rainfall from GPCC (1981–2026). Missing pre-1981. |
| `pakistan_mean_spi_12` | `float64` | Standard deviations | `[-2.5, 2.5]` | 240 (31.2%) | Annual mean 12-month SPI for Pakistan. Missing pre-1981. |
| `annual_mean_roni` | `float64` | °C departure | `[-1.8, 2.2]` | 0 (0.0%) | Annual average NOAA RONI index. Complete across 1961–2024. |

---

## 3. `data/processed/pakistan_rainfall_spi_monthly.parquet`

* **Coverage:** Monthly, `1981-01-01` to `2026-08-01` (`4,384` rows: 548 months × 8 regions).
* **Primary Key:** `(date, region)`.
* **Regions:** `Pakistan`, `Punjab`, `Sindh`, `Balochistan`, `Khyber_Pakhtunkhwa`, `Gilgit_Baltistan`, `Azad_Kashmir`, `Islamabad`.
* **Description:** Long-form regional rainfall, station counts, anomalies, and multi-scale standardized precipitation indices (`spi_1`, `spi_3`, `spi_6`, `spi_12`) area-weighted from GPCC v2025 0.5° grids.

### Columns & Fields

| Column | Unit / values | Missing cells | Definition and known missingness |
| :--- | :--- | ---: | :--- |
| `date` | Month start | 0 | Monthly observation date. |
| `region` | Category | 0 | Pakistan national and seven configured subregions. |
| `rainfall_mm` | mm/month | 0 | Area-weighted GPCC primary `precip` field. |
| `rainfall_infill_mm` | mm/month | 0 | Separate GPCC sensitivity field; not blended into primary rainfall. |
| `gauge_mean` | gauges/cell | 0 | Mean GPCC gauge metadata over the region. |
| `gauge_sum` | gauges | 0 | Sum of GPCC gauge metadata over the region. |
| `n_valid_cells` | cells | 0 | Number of cells with valid primary precipitation. |
| `n_region_cells` | cells | 0 | Number of grid cells included in the regional mask. |
| `missing_pct` | percent | 0 | Share of regional cells without valid primary precipitation. |
| `unit` | `mm/month` | 0 | Unit label carried from the source contract. |
| `frequency` | `monthly` | 0 | Frequency label carried from the source contract. |
| `rain_clim_mm` | mm/month | 0 | 1981–2010 calendar-month rainfall climatology. |
| `rain_anom_mm` | mm/month | 0 | Primary rainfall minus calendar-month climatology. |
| `rain_anom_pct` | percent | 0 | Percentage departure from calendar-month climatology. |
| `rain_infill_anom_mm` | mm/month | 0 | Infill rainfall departure from its calendar-month climatology. |
| `spi_1` | standard deviations | 0 | Gamma-fit SPI-1; one-month accumulation. |
| `spi_3` | standard deviations | 16 | Gamma-fit SPI-3; missing during the first two accumulation months for each region. |
| `spi_6` | standard deviations | 40 | Gamma-fit SPI-6; missing during the first five accumulation months for each region. |
| `spi_12` | standard deviations | 88 | Gamma-fit SPI-12; missing during the first eleven accumulation months for each region. |

Missing-cell counts above were checked against the current Parquet artifact. SPI warm-up missingness is expected from the rolling accumulation window; no rainfall values are imputed.
