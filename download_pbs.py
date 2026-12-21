"""
Try to fetch the 9 missing PBS CPI annexures from official PBS URLs only.

Install once:  pip install requests pypdf
Run:           python download_pbs.py

What it does
 1. Reads the live PBS pages and collects every .pdf/.xls/.xlsx link it finds
    (saved to pbs_links_found.txt, so you can inspect them).
 2. Matches links to the missing months and tries to download them.
 3. Also tries filename guesses in both known PBS folders.
 4. Keeps a file only if it is a real PDF/Excel AND (for PDFs) the month name
    appears in the text. Everything else is logged, not kept.
Nothing is substituted. Failures are written to pbs_log.csv.
"""
import csv, os, re, time
from datetime import date
from urllib.parse import urljoin

import requests

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

OUT = r"D:\climate-domino\data\raw\manual\pbs_cpi_annexures"
os.makedirs(OUT, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124 Safari/537.36",
     "Accept": "*/*"}
MONTHS = [(2024, 2), (2023, 2), (2023, 1), (2022, 12), (2022, 11),
          (2022, 10), (2022, 9), (2022, 8), (2022, 7)]
FULL = ["", "January", "February", "March", "April", "May", "June", "July",
        "August", "September", "October", "November", "December"]
FOLDERS = ["https://www.pbs.gov.pk/sites/default/files/price_statistics/cpi/",
           "https://www.pbs.gov.pk/wp-content/uploads/2020/07/"]
PAGES = ["https://www.pbs.gov.pk/price-statistics/", "https://www.pbs.gov.pk/cpi"] + \
        [f"https://www.pbs.gov.pk/cpi?page={i}" for i in range(0, 8)]

log_new = not os.path.exists("pbs_log.csv")
logf = open("pbs_log.csv", "a", newline="", encoding="utf-8")
log = csv.writer(logf)
if log_new:
    log.writerow(["month", "url", "result", "note", "date"])


def L(mon, url, res, note=""):
    log.writerow([mon, url, res, note, date.today()])
    logf.flush()
    print(f"{mon}  {res:8} {url} {note}")


def get(url):
    try:
        return requests.get(url, headers=H, timeout=60, allow_redirects=True)
    except Exception as e:
        class R:  # minimal stand-in
            status_code = 0
            content = b""
            text = str(e)
            headers = {}
        return R()


def collect_links():
    found = set()
    for p in PAGES:
        r = get(p)
        if r.status_code != 200:
            print("page", p, "->", r.status_code)
            continue
        txt = r.text
        for m in re.finditer(r"""["'(]([^"'()\s]+\.(?:pdf|xlsx?|PDF|XLSX?))["')]""", txt):
            found.add(urljoin(p, m.group(1)))
        for m in re.finditer(r"""href=["']([^"']+)["']""", txt):
            u = m.group(1)
            if re.search(r"\.(pdf|xlsx?)($|\?)", u, re.I):
                found.add(urljoin(p, u))
        time.sleep(0.5)
    with open("pbs_links_found.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(sorted(found)))
    print(f"{len(found)} document links saved to pbs_links_found.txt")
    return sorted(found)


def month_tokens(y, m):
    full = FULL[m]
    return [f"{full}_{y}", f"{full[:3]}_{y}", f"{full}-{y}", f"{full[:3]}-{y}",
            f"{full} {y}", f"{full.lower()}_{y}", f"{full[:3].lower()}_{y}",
            f"{full}{y}", f"{full[:3]}{y}"]


def guesses(y, m):
    full, ab = FULL[m], FULL[m][:3]
    names = [f"CPI_Monthly_Annex_{ab}_{y}.pdf", f"CPI_Monthly_Annex_{full}_{y}.pdf",
             f"CPI_Annex_{full}_{y}.pdf", f"CPI_Annex_{ab}_{y}.pdf",
             f"SPI_Monthly_Prices_Annex_{full}_{y}.pdf"]
    return [f + n for f in FOLDERS for n in names]


def check_and_save(y, m, url, r):
    ctype = r.headers.get("Content-Type", "")
    body = r.content
    is_pdf = body[:4] == b"%PDF"
    is_xlsx = body[:2] == b"PK"
    is_xls = body[:4] == b"\xd0\xcf\x11\xe0"
    if not (is_pdf or is_xlsx or is_xls):
        return False, f"not a document (Content-Type {ctype})"
    name = url.split("?")[0].rstrip("/").split("/")[-1]
    path = os.path.join(OUT, f"{y}-{m:02d}__{name}")
    tmp = path + ".part"
    with open(tmp, "wb") as f:
        f.write(body)
    note = ""
    if is_pdf and PdfReader:
        try:
            rd = PdfReader(tmp)
            text = " ".join((rd.pages[i].extract_text() or "") for i in range(min(2, len(rd.pages))))
            ok = (FULL[m].lower() in text.lower() or FULL[m][:3].lower() + " " in text.lower()) \
                and str(y)[-2:] in text
            if not ok:
                os.remove(tmp)
                return False, "PDF downloaded but month/year not found in text (wrong month?)"
            note = "month verified in PDF text"
        except Exception as e:
            note = f"saved, could not read text ({e}); CHECK MONTH MANUALLY"
    else:
        note = "saved; month NOT verified, open it and check"
    os.replace(tmp, path)
    return True, note + f" -> {path}"


def main():
    links = collect_links()
    for y, m in MONTHS:
        mon = f"{y}-{m:02d}"
        toks = [t.lower() for t in month_tokens(y, m)]
        from_site = [u for u in links if any(t in u.lower() for t in toks)]
        urls = from_site + [g for g in guesses(y, m) if g not in from_site]
        got = False
        for u in urls:
            r = get(u)
            if r.status_code != 200:
                L(mon, u, f"HTTP {r.status_code}")
                time.sleep(0.3)
                continue
            ok, note = check_and_save(y, m, u, r)
            L(mon, u, "SAVED" if ok else "REJECTED", note)
            if ok:
                got = True
                break
        if not got:
            L(mon, "-", "NOT FOUND", "no valid official file; report as gap")
    print("\nDone. See pbs_log.csv and pbs_links_found.txt")


if __name__ == "__main__":
    main()
