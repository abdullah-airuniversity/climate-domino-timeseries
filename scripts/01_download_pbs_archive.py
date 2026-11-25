"""Download source-linked PBS monthly CPI annexures into the immutable raw zone."""
from __future__ import annotations
import json
import re
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
import requests

ROOT = Path(__file__).resolve().parents[1]
PAGE_URL = "https://www.pbs.gov.pk/price-statistics/"
RAW = ROOT / "data" / "raw"
ARCHIVE = RAW / "pbs_annexures"

def run() -> dict:
    RAW.mkdir(parents=True, exist_ok=True)
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    response = requests.get(PAGE_URL, timeout=90)
    response.raise_for_status()
    page_path = RAW / "PBS-price-statistics.html"
    if not page_path.exists():
        page_path.write_bytes(response.content)
    text = response.text
    start = text.find("const cpidata1")
    if start < 0:
        raise ValueError("PBS CPI archive array cpidata1 was not found")
    end = text.find("];", start)
    if end < 0:
        raise ValueError("PBS CPI archive array is not terminated")
    section = text[start:end]
    rows = []
    failures = []
    url_months: dict[str, str] = {}
    for block in re.findall(r"\{([^{}]+)\}", section, flags=re.S):
        month_match = re.search(r"month\s*:\s*['\"]([^'\"]+)['\"]", block)
        annex_match = re.search(r"annex\s*:\s*['\"]([^'\"]+)['\"]", block)
        if not month_match or not annex_match:
            continue
        month_text, annex_ref = month_match.group(1).strip(), annex_match.group(1).strip()
        parsed = None
        for fmt in ("%b %Y", "%B %Y"):
            try:
                parsed = datetime.strptime(month_text, fmt)
                break
            except ValueError:
                continue
        if parsed is None:
            raise ValueError(f"Unrecognized PBS month label: {month_text}")
        url = ("https://www.pbs.gov.pk/" + annex_ref.lstrip("/")) if annex_ref.startswith("wp-content/") else urljoin(PAGE_URL, annex_ref)
        if url in url_months:
            failures.append({"month": parsed.strftime("%Y-%m"), "url": url,
                "expected_filename": f"{parsed:%Y-%m}__{Path(urlparse(url).path).name}",
                "error": f"PBS archive reuses URL already assigned to {url_months[url]}; content date must be verified",
                "expected_columns": ["month", "item", "geography", "unit", "price_or_index"]})
            continue
        url_months[url] = parsed.strftime("%Y-%m")
        suffix = Path(urlparse(url).path).suffix.lower()
        if suffix not in {".xlsx", ".xls", ".pdf", ".docx"}:
            raise ValueError(f"Unexpected PBS annexure type: {url}")
        filename = f"{parsed:%Y-%m}__{Path(urlparse(url).path).name}"
        target = ARCHIVE / filename
        if not target.exists():
            try:
                downloaded = requests.get(url, timeout=120)
                downloaded.raise_for_status()
            except requests.RequestException as exc:
                failures.append({"month": parsed.strftime("%Y-%m"), "url": url, "expected_filename": filename, "error": str(exc), "expected_columns": ["month", "item", "geography", "unit", "price_or_index"]})
                continue
            target.write_bytes(downloaded.content)
        rows.append({"month": parsed.strftime("%Y-%m"), "label": month_text, "url": url,
                     "filename": str(target.relative_to(ROOT)).replace("\\", "/"),
                     "bytes": target.stat().st_size})
    if not rows:
        raise ValueError("No PBS CPI annexures were parsed")
    # This is a derived index, stored in interim, not in immutable raw data.
    interim = ROOT / "data" / "interim"
    interim.mkdir(parents=True, exist_ok=True)
    (interim / "pbs_archive_index.json").write_text(json.dumps({"source_url": PAGE_URL,
        "downloaded_on": date.today().isoformat(), "records": rows, "failures": failures}, indent=2), encoding="utf-8")
    return {"page": str(page_path), "records": len(rows), "unique_files": len({row['url'] for row in rows}),
            "first_month": rows[-1]["month"], "last_month": rows[0]["month"], "failures": len(failures)}

if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
