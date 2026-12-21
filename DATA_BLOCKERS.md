# Data blockers and manual-file contracts

Source checks last updated: 2026-12-06 (Asia/Karachi). Do not fabricate or interpolate the missing source records. Place supplied files under `data/raw/manual/`; parsers and contracts will validate them before use.

## Rainfall archive (CHIRPS v3 blocked; GPCC v2025 adopted)

- **CHIRPS v3 (blocked, preserved separately):** `https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/cogs/chirps-v3.0.YYYY.MM.cog` (and `/tifs/`) timed out on TCP connect (`128.111.100.31`, ports 80 and 443) for `1996-03` on 2026-11-25. The 184 existing CHIRPS v3 windows in `data/raw/chirps_v3_pakistan/` (0.05° EPSG:4326) are preserved untouched and are not blended with GPCC.
- **GPCC v2025 0.5° (adopted primary rainfall source):** GPCC Precipitation Analysis Monthly Version 2025 (`https://opendata.dwd.de/climate_environment/GPCC/GPCC_Precipitation_Analysis_Monthly/Version_2025/050_degree/`, DOI `10.5676/DWD_GPCC/MONTHLY_V2025_050`), covering **1981-01 through 2026-08** in 29 `.nc.gz` packages (9 multi-year 1981–2024 + 20 monthly 2025-01–2026-08) with official DWD MD5 sidecars under `data/raw/gpcc_v2025/`. `precip` (`mm/month`) is the primary rainfall field; `precip_infill` is a separate sensitivity field; `gauge` and `gauge_int` metadata and missingness are preserved. See `DECISIONS.md` (2026-11-25) for the 0.05° → 0.5° resolution tradeoff.

## Tested official rainfall alternative (not yet adopted)

- Adopted (2026-11-25): GPCC Precipitation Analysis Monthly Version 2025, 0.5° grid, global land rainfall in mm/month, published by DWD (DOI `10.5676/DWD_GPCC/MONTHLY_V2025_050`), archive `https://opendata.dwd.de/climate_environment/GPCC/GPCC_Precipitation_Analysis_Monthly/Version_2025/050_degree/`. Full coverage **1981-01 through 2026-08** (29 `.nc.gz` packages + 29 `readme_md5_*_v2025_050.txt` sidecars) downloaded and MD5-verified under `data/raw/gpcc_v2025/`. `precip` is the primary rainfall field; `precip_infill` is retained as a separate sensitivity field; `gauge`/`gauge_int` and missingness are preserved. See `DECISIONS.md` for the 0.05° → 0.5° resolution tradeoff.

## Pakistan economic series coverage

- Portal: https://easydata.sbp.org.pk/
- Series metadata pages: Policy target rate https://easydata.sbp.org.pk/apex/f?cs=13D7590643363136B3450AEAF0AD26B0F&p=10%3A220%3A6333632445412%3A%3ANO%3ARP%3AP220_SERIES_KEY%2CP220_PAGE_ID%3ATS_GP_IR_SIRPR_AH.SBPOL0030%2C1 ; CPI and exchange-rate series are discoverable in EasyData.
- Acquired: user-supplied `data/raw/manual/SBP-EasyData-Policy-Rates.csv` (194 rate decision observations, three distinct series; event dates preserved) and direct official SBP monthly workbook `data/raw/SBP-IBF_Arch.xls` (monthly USD rate Jan 1957–Oct 2026; older multi-month summary rows excluded by parser).
- Available now: official PBS monthly-review documents for 2025-04–2026-10 and `data/raw/manual/pakistan_monthly_food_cpi.csv`, extracted from the National CPI food group. Local structural check: 38 rows, two series, 19 months, no missing cells or duplicate date/series pairs, official source URL and base-year on each row. The World Bank monthly workbook has Pakistan food-CPI observations through 2025-03; the PBS extraction extends through 2026-10. A continuous YoY target can be formed from the World Bank/PBS YoY measures after overlap and definition checks.
- Still needed for a complete domestic inflation core chain: official Pakistan headline CPI index/YoY series with a compatible historical definition. The PBS price page provides headline CPI MoM/YoY chart observations Feb 2024–Oct 2026; the World Bank workbook has headline and food series through Mar 2025. Keep measures and source boundaries explicit.
- Secondary validation only: `EconomyOfPakistan-inflation.csv` (Sep 2021–Oct 2026; PBS/SBP-attributed) and `EconomyOfPakistan-exchange-rates.csv` were downloaded from a third-party static API after the official EasyData automation returned HTTP 403. Their source evidence is retained; do not treat these copies as primary or silently merge them. Policy-rate archive is primary user-provided SBP export.
- Provenance & definition check (resolved 2026-11-25): `data/raw/manual/pbs_monthly_reviews/` (19 official PBS Monthly Review `.pdf`/`.docx` files, `2025-04`–`2026-10`) and `data/raw/manual/pakistan_monthly_food_cpi.csv` are validated against the original source tables in `tests/test_phase1_sources.py`. Cross-check against `WorldBank-Inflation-data.xlsx` (`fcpi_m`, `PAK`) confirms `2025-03` = `278.34` (World Bank `278.3444`) and `2024-10`–`2025-02` year-ago references match to 2 decimal places (`Food & Non-alcoholic Beverages`, Base `2015-16=100`); keep source transitions explicit when joining. SBP EasyData API access returned HTTP 403 in this environment.
- Known unit/frequency issue: policy rates have irregular decision dates, not a monthly frequency. A monthly state must be defined in code from those events (e.g. carry last announced target within month) and tested before use.

## PBS monthly CPI annexure holes

- Archive page: https://www.pbs.gov.pk/price-statistics/
- Failed archive entries and exact URLs are recorded in `data/interim/pbs_archive_index.json` (9 entries as of this run, including the page's February 2024 URL collision: it resolves to a PDF explicitly labeled March 2024). A public PBS-transcription repository's monthly source inventory lists the same annexure URLs; its parsed monthly item-price data only covers Jul 2025–Jun 2026 and therefore does not recover these months. The alternate official `/sites/default/files/price_statistics/cpi/` monthly-review PDF paths for several 2022 months are discoverable in search indexing as of 2026-12-06; these are group-level CPI review reports, not the missing item-price annexures. Local retrieval was blocked by the network sandbox, so no PDF was ingested or parsed.
- Expected filenames follow `data/raw/pbs_annexures/YYYY-MM__<official-annexure-filename>`; for manually provided files use `data/raw/manual/pbs_cpi_annexures/YYYY-MM__<official-filename>.pdf` or `.xlsx`.
- Expected columns after extraction: `month,item,geography,unit,price_or_index`.
- Still needed: `2024-02`, `2022-07`, `2022-08`, `2022-09`, `2022-10`, `2022-11`, `2022-12`. January and February 2023 are now in `data/raw/manual/pbs_cpi_annexures/` as official one-page, 51-item PDFs; their month labels were verified. The PDF row parser/contract is not yet implemented, so they remain raw source evidence only.
- The available chart series begins later than some annexures and is not a substitute for missing item-price tables. Missing archive links are not filled from other months.
- Archive recovery follow-up on 2026-11-25: Wayback CDX returned no PDF-mimetype snapshots for the seven checked 2022-07–2022-12 and 2023-02 annexure URLs; the only HTTP-200 captures were HTML pages (soft error pages), not annexure documents. A subsequent official PBS-only recovery run downloaded month-verified January and February 2023 annexures (URLs and hashes are recorded in `data/MANIFEST.md`). Seven month gaps remain: February 2024 (duplicate pointer resolving to March 2024) and July–December 2022. The search-index text and third-party values were not treated as raw data.
- A later web-index check (2026-12-06) exposed official monthly review PDFs under an alternate path, including July, August, September, October, and December 2022 and January 2023. These reports contain national food and perishable/non-perishable group CPI tables, a distinct group-level outcome that may support a separate analysis. They do not replace item-price annexures or permit item-level pass-through analysis. The execution environment blocked direct PBS retrieval, so these PDFs were not ingested, checked against source tables, or analyzed. Search-result text is not treated as raw evidence.
- Omitted item-price months (logged in `DECISIONS.md`, 2026-11-25): seven historical monthly item-price annexure PDFs remain unavailable on `www.pbs.gov.pk` and are omitted from item-level analysis without substitution:
  - `2022-07`: `https://www.pbs.gov.pk/wp-content/uploads/2020/07/SPI_Monthly_Prices_Annex_July_2022.pdf` (HTTP 404)
  - `2022-08`: `https://www.pbs.gov.pk/wp-content/uploads/2020/07/SPI_Monthly_Prices_Annex_August_2022.pdf` (HTTP 404)
  - `2022-09`: `https://www.pbs.gov.pk/wp-content/uploads/2020/07/SPI_Monthly_Prices_Annex_September_2022.pdf` (HTTP 404)
  - `2022-10`: `https://www.pbs.gov.pk/wp-content/uploads/2020/07/SPI_Monthly_Prices_Annex_October_2022.pdf` (HTTP 404)
  - `2022-11`: `https://www.pbs.gov.pk/wp-content/uploads/2020/07/CPI_Annex_November_2022.pdf` (HTTP 404)
  - `2022-12`: `https://www.pbs.gov.pk/wp-content/uploads/2020/07/CPI_Annex_December_2022.pdf` (HTTP 404)
  - `2024-02`: `https://www.pbs.gov.pk/wp-content/uploads/2020/07/CPI_Monthly_Prices_Annex_0.pdf` (HTTP 200, but PDF text is March 2024; no Feb 2024 item-price annexure in PBS media catalog)
- User-supplied `SPI_Monthly_Prices_Annex_Feb_2025.pdf` is present and verified as February 2025 (51 items); it does not address the seven omitted archive months.

## Flood event source record

- NDMA reports document major Pakistani flood events in 2010 and 2022 and the 2025 monsoon flood season; PMD FFD lists annual hydrological flood reports: https://ffd.pmd.gov.pk/flood-reports
- No blocker for a sourced annual event indicator. The analysis must define its event rule and retain the source in the event table; a 2025 monsoon indicator does not imply a single nationwide river-flood definition.
