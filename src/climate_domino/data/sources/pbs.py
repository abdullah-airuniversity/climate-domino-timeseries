"""Pakistan PBS chart and item-price parsers."""
from __future__ import annotations
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import pandas as pd
from pypdf import PdfReader

def parse_pbs_inflation_chart(raw_html_path: Path) -> pd.DataFrame:
    """Parse PBS's published monthly national inflation chart, percent changes."""
    text = raw_html_path.read_text(encoding="utf-8",errors="replace")
    start = text.find("text: 'General Inflation Trends (%)'")
    if start < 0: raise ValueError("PBS monthly inflation chart was not found")
    section = text[start:text.find("drawChart();", start)]
    categories = re.search(r"categories:\s*\[(.*?)\]", section, re.S)
    series = re.findall(r"name:\s*'Inflation Rates \((MoM|YoY)\)',\s*data:\s*\[(.*?)\]", section, re.S)
    if not categories or len(series) != 2: raise ValueError("PBS monthly chart structure changed")
    labels = re.findall(r"""['"]([^'"]+)['"]""", categories.group(1))
    values = {key: [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", data)] for key,data in series}
    if any(len(v) != len(labels) for v in values.values()): raise ValueError("PBS chart dates and values have mismatched lengths")
    dates = pd.to_datetime(labels, format="%B %Y", errors="coerce")
    dates = dates.where(dates.notna(), pd.to_datetime(labels, format="%b %Y", errors="coerce"))
    out = pd.DataFrame({"cpi_mom_pct": values["MoM"], "cpi_yoy_pct": values["YoY"]}, index=dates)
    out.index.name = "date"
    if out.index.has_duplicates or out.index.isna().any(): raise ValueError("PBS chart contains duplicate or invalid monthly dates")
    return out.sort_index()

def parse_pbs_annexure_xlsx(raw_path: Path) -> pd.DataFrame:
    """Return PBS item prices in PKR per stated unit, by city and month."""
    month_match = re.search(r"(\d{4})-(\d{2})__", raw_path.name)
    if not month_match: month_match = re.search(r"(\d{4})-(\d{2})", raw_path.name)
    if month_match:
        date = pd.Timestamp(int(month_match.group(1)), int(month_match.group(2)), 1)
    else:
        month_names = {"jan":1,"feb":2,"mar":3,"apr":4,"may":5,"jun":6,"jul":7,"aug":8,"sep":9,"oct":10,"nov":11,"dec":12}
        match = re.search(r"(?i)(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z_-]*(20\d{2})", raw_path.name)
        if not match: raise ValueError(f"PBS annexure filename lacks a recognizable month: {raw_path.name}")
        date = pd.Timestamp(int(match.group(2)), month_names[match.group(1).lower()], 1)
    book = pd.ExcelFile(raw_path, engine="openpyxl")
    chunks = []
    for sheet in book.sheet_names:
        if not sheet.lower().startswith("items "): continue
        frame = pd.read_excel(book, sheet_name=sheet, header=1)
        if not {"Description", "Unit"}.issubset(frame.columns): continue
        geo_columns = [c for c in frame.columns if c not in {"S. No.", "Description", "Unit"} and not str(c).startswith("Unnamed:") ]
        if not geo_columns: continue
        tidy = frame.melt(id_vars=[c for c in ["S. No.","Description","Unit"] if c in frame.columns], value_vars=geo_columns, var_name="city", value_name="price_pkr")
        tidy["price_pkr"] = pd.to_numeric(tidy["price_pkr"], errors="coerce")
        tidy = tidy.dropna(subset=["price_pkr"])
        tidy["date"] = date
        tidy = tidy.rename(columns={"Description":"item","Unit":"unit"}).set_index("date")
        chunks.append(tidy)
    if not chunks: raise ValueError(f"No item-price tables found in {raw_path.name}")
    return pd.concat(chunks).sort_index()

def read_pbs_archive_index(index_path: Path) -> dict:
    return json.loads(index_path.read_text(encoding="utf-8"))


def extract_pbs_monthly_review_food_cpi(review_path: Path) -> dict[str, float]:
    """Extract National Food & Non-alcoholic Beverages CPI (Base 2015-16) from a PBS review."""
    if review_path.suffix.lower() == ".pdf":
        reader = PdfReader(review_path)
        for page in reader.pages:
            text = page.extract_text() or ""
            if "National Consumer Price Index" in text or "Consumer Price Index (National)" in text:
                if "Base 2015-16" not in text:
                    raise ValueError(f"Expected Base 2015-16 in {review_path.name}")
                for line in text.splitlines():
                    if "Food & Non-alcoholic" in line:
                        nums = [float(x) for x in re.findall(r"-?\d+\.\d+", line)]
                        if len(nums) >= 6 and abs(nums[0] - 34.58) < 1e-6:
                            return {
                                "weight": nums[0],
                                "index": nums[1],
                                "prev_index": nums[2],
                                "yoy_index": nums[3],
                                "mom_pct": nums[4],
                                "yoy_pct": nums[5],
                            }
    elif review_path.suffix.lower() == ".docx":
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        with zipfile.ZipFile(review_path) as zf:
            root = ET.fromstring(zf.read("word/document.xml"))
        for tbl in root.findall(".//w:tbl", ns):
            tbl_text = "".join(tbl.itertext())
            if "Food" in tbl_text and "34.58" in tbl_text:
                for tr in tbl.findall(".//w:tr", ns):
                    cells = ["".join(tc.itertext()).strip() for tc in tr.findall(".//w:tc", ns)]
                    if any("Food" in c for c in cells) and any("34.58" in c for c in cells):
                        nums = [float(x) for c in cells[2:] for x in re.findall(r"-?\d+\.\d+", c)]
                        if len(nums) >= 6 and abs(nums[0] - 34.58) < 1e-6:
                            return {
                                "weight": nums[0],
                                "index": nums[1],
                                "prev_index": nums[2],
                                "yoy_index": nums[3],
                                "mom_pct": nums[4],
                                "yoy_pct": nums[5],
                            }
    raise ValueError(f"Could not extract National Food CPI Table 1 row from {review_path.name}")


def parse_pbs_monthly_food_cpi_csv(csv_path: Path) -> pd.DataFrame:
    """Parse and validate the extracted PBS monthly National Food CPI CSV."""
    frame = pd.read_csv(csv_path, dtype={"date": str, "base_year": str})
    required = {"date", "series", "value", "unit", "frequency", "base_year", "source_url"}
    if not required.issubset(frame.columns):
        raise ValueError(f"Missing required columns in {csv_path.name}: {sorted(required - set(frame.columns))}")
    if frame.isna().any().any():
        raise ValueError(f"{csv_path.name} contains missing cells")
    frame["date"] = pd.to_datetime(frame["date"], format="%Y-%m", errors="raise")
    frame["value"] = pd.to_numeric(frame["value"], errors="raise")
    if frame.duplicated(["date", "series"]).any():
        raise ValueError(f"{csv_path.name} contains duplicate (date, series) rows")
    if not frame["frequency"].eq("monthly").all():
        raise ValueError(f"{csv_path.name} has non-monthly frequency")
    if not frame["base_year"].eq("2015-16").all():
        raise ValueError(f"{csv_path.name} has unexpected CPI base year")
    if not frame["source_url"].str.startswith("https://www.pbs.gov.pk/").all():
        raise ValueError(f"{csv_path.name} has non-PBS source URLs")
    return frame.sort_values(["series", "date"]).reset_index(drop=True)
