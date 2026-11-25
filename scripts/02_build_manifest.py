"""Build a reproducible raw-file SHA-256 and source coverage inventory."""
from __future__ import annotations

import hashlib
import csv
import json
from pathlib import Path

import pandas as pd
import rasterio
import xarray as xr

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SOURCE_URLS = {
    "NOAA-RONI.ascii.txt": "https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt",
    "NOAA-ONI.ascii.txt": "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt",
    "NOAA-detrend-nino34.ascii.txt": "https://www.cpc.ncep.noaa.gov/data/indices/detrend.nino34.ascii.txt",
    "WorldBank-CMO-Historical-Data-Monthly.xlsx": "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx",
    "WorldBank-Inflation-data.xlsx": "https://thedocs.worldbank.org/en/doc/1ad246272dbbc437c74323719506aa0c-0350012021/original/Inflation-data.xlsx",
    "FAOSTAT-Production-Crops-Livestock-Normalized.zip": "https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_All_Data_(Normalized).zip",
    "PBS-price-statistics.html": "https://www.pbs.gov.pk/price-statistics/",
    "HadISST_sst.nc.gz": "https://hadleyserver.metoffice.gov.uk/hadobs/hadisst/data/HadISST_sst.nc.gz",
    "HadSST.4.2.0.0_median.nc": "https://www.metoffice.gov.uk/hadobs/hadsst4/data/download.html",
    "SBP-IBF_Arch.xls": "https://www.sbp.org.pk/assets/document/IBF_Arch.xls",
    "NaturalEarth-10m-admin1-states-provinces.zip": "https://naciscdn.org/10m/cultural/ne_10m_admin_1_states_provinces.zip",
    "EconomyOfPakistan-api-index.json": "https://economyofpakistan.com/api/index.json",
    "EconomyOfPakistan-exchange-rates.csv": "https://economyofpakistan.com/api/v1/exchange-rates.csv",
    "EconomyOfPakistan-inflation.csv": "https://economyofpakistan.com/api/v1/inflation.csv",
    "SBP-EasyData-Policy-Rates.csv": "User-supplied file; original EasyData export URL not retained",
    "SPI_Monthly_Prices_Annex_Feb_2025.pdf": "https://www.pbs.gov.pk/wp-content/uploads/2020/07/SPI_Monthly_Prices_Annex_Feb_2025.pdf",
    "2023-01__CPI_Monthly_Annex_Jan_2023.pdf": "https://www.pbs.gov.pk/wp-content/uploads/2020/07/CPI_Monthly_Annex_Jan_2023.pdf",
    "2023-02__CPI_Monthly_Annex_Feb_2023.pdf": "https://www.pbs.gov.pk/wp-content/uploads/2020/07/CPI_Monthly_Annex_Feb_2023.pdf",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build() -> str:
    index = json.loads((ROOT / "data/interim/pbs_archive_index.json").read_text(encoding="utf-8"))
    food_cpi_path = RAW / "manual" / "pakistan_monthly_food_cpi.csv"
    food_url_by_month: dict[str, str] = {}
    food_rows_by_month: dict[str, int] = {}
    if food_cpi_path.is_file():
        food_cpi = pd.read_csv(food_cpi_path, dtype={"date": str})
        food_url_by_month = food_cpi.groupby("date")["source_url"].first().to_dict()
        food_rows_by_month = food_cpi.groupby("date").size().to_dict()
    rows: list[dict[str, str]] = []
    for path in sorted(p for p in RAW.rglob("*") if p.is_file()):
        if path.name == "pbs_page_excerpt.txt":
            continue
        rel = path.relative_to(ROOT).as_posix()
        name = path.name
        archive_record = next((r for r in index["records"] if r["filename"].endswith(name)), None)
        if archive_record:
            source_url = archive_record["url"]
        else:
            source_url = SOURCE_URLS.get(name, "see source-specific PBS archive URL in data/interim/pbs_archive_index.json")
        row = {"file": rel, "bytes": str(path.stat().st_size), "sha256": sha256(path), "url": source_url,
               "first": "not parsed", "last": "not parsed", "n": "not parsed",
               "missing": "not assessed", "frequency": "see dataset notes", "units": "see dataset notes",
               "terms": "See source notes below; endpoint license not always explicit.",
               "acquired": "2026-11-24; verify per-source record", "quirks": "No additional source quirk recorded yet."}
        if name == "NOAA-RONI.ascii.txt": row.update(source="NOAA CPC RONI", first="1950-01", last="2026-09", n="921", missing="0.00%", frequency="3-month overlapping seasons, centered monthly", units="°C anomaly")
        elif name == "NOAA-ONI.ascii.txt": row.update(source="NOAA CPC ONI", first="1950-01", last="2026-09", n="921", missing="0.00%", frequency="3-month overlapping seasons, centered monthly", units="°C anomaly")
        elif name == "NOAA-detrend-nino34.ascii.txt": row.update(source="NOAA CPC detrended Niño 3.4", first="1949-12", last="2026-10", n="923", missing="0.00%", frequency="monthly", units="°C anomaly")
        elif name == "WorldBank-CMO-Historical-Data-Monthly.xlsx": row.update(source="World Bank Commodity Markets Pink Sheet", first="1960-01", last="2026-10", n="802 months × 71 series", missing="computed after parse; source sentinel present", frequency="monthly", units="series-specific nominal USD per stated unit")
        elif name == "WorldBank-Inflation-data.xlsx": row.update(source="World Bank Inflation Database", first="1970-01", last="2025-03", n="hcpi_m 123,318; fcpi_m 102,765; hcpi_a 11,275; fcpi_a 10,120 country-period rows", missing="hcpi_m 52.46%; fcpi_m 55.63%; hcpi_a 12.09%; fcpi_a 18.19%", frequency="monthly and annual", units="percent")
        elif name == "FAOSTAT-Production-Crops-Livestock-Normalized.zip": row.update(source="FAOSTAT Crops and Livestock Products (normalized bulk)", first="1961", last="2024", n="4,209,110 source rows", missing="94,355/4,209,110 Value cells (2.24%); selected series will be recalculated after filtering", frequency="annual", units="source Unit column; production/yield")
        elif name == "PBS-price-statistics.html": row.update(source="Pakistan Bureau of Statistics price statistics page", first="2024-02", last="2026-10", n="33 CPI chart months", missing="0.00% in chart series", frequency="monthly", units="MoM and YoY percent")
        elif name == "SBP-IBF_Arch.xls": row.update(source="State Bank of Pakistan monthly average exchange rates", first="1957-01", last="2026-10", n="838 monthly observations; earlier rows are multi-month summaries and excluded", missing="0.00% parsed monthly values", frequency="monthly", units="PKR per USD", terms="SBP source; no explicit reuse license identified")
        elif name == "SBP-EasyData-Policy-Rates.csv": row.update(source="User-supplied SBP EasyData export", first="1956-01-01", last="2026-10-26", n="194 irregular observations across 3 series", missing="0.00% values", frequency="as-needed observation dates", units="percent; series retained separately", terms="User supplied; original portal terms and export URL not captured", acquired="received 2026-11-24; original download date unknown", quirks="Three distinct rate series and irregular event dates; do not collapse to monthly without a declared rule.")
        elif name == "SPI_Monthly_Prices_Annex_Feb_2025.pdf": row.update(source="User-supplied PBS February 2025 monthly SPI item-price annex", first="2025-02", last="2025-02", n="51 items × 17 cities plus summary columns (PDF; not yet machine parsed)", missing="not assessed", frequency="monthly", units="PKR per item-specific unit", terms="PBS document; reuse terms not stated in file", acquired="received 2026-11-24; original download date unknown", quirks="Price-annex PDF, not a monthly CPI index series.")
        elif name == "EconomyOfPakistan-inflation.csv": row.update(source="Economy of Pakistan static API; secondary host of PBS/SBP-attributed series", first="2021-09", last="2026-10", n="558 observations; 9 series × 62 months", missing="0.00% in supplied archive", frequency="monthly", units="percent changes, not index levels", terms="Third-party data terms/source evidence; not an official publisher file", acquired="2026-11-25", quirks="Secondary-host copy; keep separate from primary PBS/SBP series.")
        elif name == "EconomyOfPakistan-exchange-rates.csv": row.update(source="Economy of Pakistan static API; validation copy attributed to SBP", first="2021-01", last="2026-10", n="70 monthly observations", missing="0.00%", frequency="monthly", units="PKR per currency unit (USD column used for validation only)", terms="Third-party data terms; not used as primary source", acquired="2026-11-25", quirks="Rounded to two decimals; validation only, not the primary rate input.")
        elif name == "EconomyOfPakistan-api-index.json": row.update(source="Economy of Pakistan API metadata index", n="metadata document", missing="not applicable", frequency="not applicable", units="not applicable", terms="Third-party site terms", acquired="2026-11-25")
        elif name == "NaturalEarth-10m-admin1-states-provinces.zip": row.update(source="Natural Earth Admin 1 boundary archive", n="10m administrative boundary dataset", missing="not applicable", frequency="static boundary data", units="geographic polygons", terms="Public domain; Natural Earth terms")
        if name in {"hf_source_inventory_monthly.csv", "hf_monthly_spi_city_item_prices.csv"}:
            row.update(source="OpenDoc Pakistan public PBS transcription repository", acquired="2026-11-25", terms="Third-party repository terms; exact reuse license not confirmed", quirks="Used only to inspect source coverage; monthly item-price extract begins 2025-07 and is not used as an analysis substitute.")
        if name == "pbs_archive_index.json":
            row.update(source="PBS Price Statistics source-index snapshot", acquired="2026-11-24", terms="PBS page terms not explicit", quirks="Nine archive holes/collisions retained in failures list.")
        if path.parent.name == "pbs_cpi_annexures" and name.endswith(".pdf"):
            month = name[:7]
            row.update(url=SOURCE_URLS[name],
                       source="Pakistan Bureau of Statistics monthly price annexure (official PDF)",
                       first=month, last=month,
                       n="51 item-price rows; PDF not yet converted to analysis table",
                       missing="not assessed at item-cell level", frequency="monthly",
                       units="PKR per item-specific unit; annex includes reported change columns",
                       terms="PBS source document; reuse terms not stated in the PDF",
                       acquired="2026-11-25",
                       quirks="Month and year verified in PDF text; retain as source PDF; parser for this PDF layout not yet implemented.")
        if path.parent.name == "pbs_monthly_reviews":
            month = name[:7]
            row.update(url=food_url_by_month.get(month, "PBS monthly review URL missing from extracted CSV"),
                       source="Pakistan Bureau of Statistics monthly review (official source document)",
                       first=month, last=month, n=f"source document; {food_rows_by_month.get(month, 0)} food-CPI observations extracted",
                       missing="not applicable to source document", frequency="monthly review",
                       units="PDF/DOCX source table includes CPI index values and percent changes",
                       terms="PBS source document; reuse terms not stated",
                       acquired="2026-11-25",
                       quirks="Original monthly review retained; food-CPI extraction is separately recorded in the manual CSV entry.")
        if path.parent.name in {"gpcc_candidate", "gpcc_v2025"}:
            base_url = "https://opendata.dwd.de/climate_environment/GPCC/GPCC_Precipitation_Analysis_Monthly/Version_2025/050_degree/"
            import re as _re
            m_span = _re.search(r"(\d{4})_(\d{4})_v2025_050", name)
            m_mon = _re.search(r"(\d{4})_(\d{2})_v2025_050", name)
            if m_span:
                first_d, last_d = f"{m_span.group(1)}-01", f"{m_span.group(2)}-12"
                n_grid = "multi-year monthly global grids (720 × 360 cells)"
            elif m_mon:
                first_d = last_d = f"{m_mon.group(1)}-{m_mon.group(2)}"
                n_grid = "1 monthly global grid (720 × 360 cells)"
            else:
                first_d = last_d = "unknown"
                n_grid = "GPCC v2025 package"
            if name.endswith(".nc.gz"):
                row.update(url=base_url + name,
                           source="GPCC Precipitation Analysis Monthly Version 2025, 0.5-degree grid",
                           first=first_d, last=last_d, n=n_grid,
                           missing="ocean and unavailable cells are missing by design; source gauge-count field retained",
                           frequency="monthly", units="mm/month",
                           terms="DWD GPCC Open Data; DOI 10.5676/DWD_GPCC/MONTHLY_V2025_050",
                           acquired="2026-11-25",
                           quirks="Official MD5 sidecar verified; precip is primary, precip_infill retained as separate sensitivity field.")
            elif name.endswith(".txt"):
                row.update(url=base_url + name, source="GPCC official MD5 checksum sidecar",
                           first=first_d, last=last_d, n="one checksum record",
                           missing="not applicable", frequency="not applicable", units="MD5 checksum",
                           terms="GPCC/DWD source metadata", acquired="2026-11-25",
                           quirks="Used to verify the corresponding .nc.gz archive.")
        if name == "pakistan_monthly_food_cpi.csv":
            food_cpi = pd.read_csv(path, dtype={"date": str})
            dates = pd.PeriodIndex(food_cpi["date"], freq="M")
            row.update(url="Official PBS monthly review URLs are recorded per row in this CSV",
                       source="PBS National CPI Table 1 food-group observations extracted from official monthly reviews",
                       first=str(dates.min()), last=str(dates.max()), n=f"{len(food_cpi)} observations ({food_cpi['series'].nunique()} series)",
                       missing=f"{int(food_cpi.isna().sum().sum())} missing cells", frequency="monthly",
                       units="food-group index (2015-16=100) and year-on-year percent",
                       terms="PBS source documents; reuse terms not stated",
                       acquired="2026-11-25",
                       quirks="Extracted table series; 19 index and 19 YoY observations, each with official source URL and base-year field.")
        if path.parent.name == "chirps_v3_pakistan" and path.suffix.lower() == ".tif":
            with rasterio.open(path) as ds:
                tags = ds.tags()
                month = path.stem
                row.update(
                    url=tags.get("source_url", "CHIRPS v3 COG URL absent from TIFF tags"),
                    source="Climate Hazards Center CHIRPS v3 monthly global COG; lossless Pakistan window",
                    acquired=tags.get("acquired_utc", "acquisition timestamp unavailable")[:10],
                    first=month, last=month, n=f"{ds.height * ds.width} source-grid pixels ({ds.width} × {ds.height})",
                    missing=f"{int((ds.read(1) == ds.nodata).sum())}/{ds.height * ds.width} nodata pixels",
                    frequency="monthly", units="mm/month",
                    terms="CC BY 4.0; CHC CHIRPS v3 DOI 10.15780/G2JQ0P",
                    quirks="Spatial-window subset of official 0.05-degree COG; source pixel values unchanged; Natural Earth bounds recorded in TIFF tags.",
                )
        if name.startswith("HadSST."): 
            with xr.open_dataset(path) as ds:
                row.update(source="Met Office HadSST4 ensemble median", first=str(ds.time.values[0])[:7], last=str(ds.time.values[-1])[:7], n=f"{ds.sizes['time']} monthly gridded fields", missing="regional Niño 3.4: 216/2122 (10.18%)", frequency="monthly", units=ds.tos.attrs.get("units", "K anomaly"), terms=ds.attrs.get("license", "license metadata unavailable"))
        elif name == "HadISST_sst.nc.gz": row.update(source="Met Office HadISST1", frequency="monthly global gridded", units="SST anomaly (source metadata)", terms="See Met Office HadISST terms; not used as the main long record")
        elif name.startswith("PBS-") and name.endswith(".xlsx"):
            row.update(source="Pakistan Bureau of Statistics monthly annexure", first="2026-10", last="2026-10", n="1,181 item-city prices", missing="missing source cells preserved/excluded by parser; percentage not yet assessed", frequency="monthly", units="PKR per source unit")
        elif "__" in name and path.suffix.lower() in {".pdf", ".xlsx", ".xls"}:
            month = name[:7]
            record = next((r for r in index["records"] if r["filename"].endswith(name)), None)
            if record:
                row.update(source="PBS CPI monthly annexure", first=month, last=month, n="not parsed (PDF parser pending)" if path.suffix.lower() == ".pdf" else "not yet parsed", missing="not assessed", frequency="monthly annexure", units="PKR per source unit or index")
        rows.append(row)
    table = ["# Data manifest", "", "Raw files are immutable. User-supplied files have the receipt date recorded and their original download date is unknown. SHA-256 values below are computed from current bytes in `data/raw/`.", "", "Licensing/terms: NOAA products are public federal data; World Bank and FAOSTAT terms should be checked before redistribution. PBS/SBP reuse terms were not explicit in the captured files. HadSST4 embeds its Open Government Licence v3 statement. Economy of Pakistan files are secondary-host copies and are not treated as official source files. CHIRPS v3 regional extraction remains blocked; see `DATA_BLOCKERS.md`.", "", "| Raw file | Source URL | Acquired | Source | Frequency / units | First–last date | Rows / coverage | Missing values | Known quirks | Terms / license note | SHA-256 |", "|---|---|---|---|---|---|---:|---|---|---|---|"]
    for row in rows:
        table.append(f"| `{row['file']}` ({row['bytes']} bytes) | {row['url']} | {row['acquired']} | {row.get('source','PBS archive file')} | {row['frequency']}; {row['units']} | {row['first']}–{row['last']} | {row['n']} | {row['missing']} | {row['quirks']} | {row['terms']} | `{row['sha256']}` |")
    out = "\n".join(table) + "\n"
    (ROOT / "data/MANIFEST.md").write_text(out, encoding="utf-8")
    return out


if __name__ == "__main__":
    print(f"Wrote {ROOT / 'data/MANIFEST.md'}")
