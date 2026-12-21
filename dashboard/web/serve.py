"""Small read-only HTTP server for the custom Climate Domino web dashboard."""
from __future__ import annotations

import argparse
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
WEB = Path(__file__).resolve().parent


def _table(result_id: str) -> list[dict]:
    reg_path = ROOT / "results" / "registry.json"
    if not reg_path.is_file():
        return []
    registry = json.loads(reg_path.read_text(encoding="utf-8"))
    entry = registry.get("results", {}).get(result_id)
    if not entry:
        return []
    path = ROOT / str(entry.get("payload", "")).replace("\\", "/")
    if not path.is_file():
        return []
    table = pd.read_csv(path)
    return table.astype(object).where(pd.notna(table), None).to_dict(orient="records")


def _payload() -> dict:
    monthly_path = ROOT / "data" / "processed" / "monthly_master.parquet"
    frame = pd.read_parquet(monthly_path) if monthly_path.is_file() else pd.DataFrame()
    if not frame.empty:
        frame["date"] = pd.to_datetime(frame["date"]).dt.strftime("%Y-%m-%d")
        frame = frame.astype(object).where(pd.notna(frame), None)
    reg_path = ROOT / "results" / "registry.json"
    registry = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.is_file() else {}
    params = registry.get("results", {}).get("T-GLB-01", {}).get("params", {})
    regions = params.get("regional_boxes", {})
    coords = {}
    for name, spec in regions.items():
        bounds = spec.get("bounds")
        if bounds and len(bounds) == 4:
            coords[name] = {"lon": (bounds[0] + bounds[2]) / 2, "lat": (bounds[1] + bounds[3]) / 2}
    coords["Pakistan"] = {"lon": 69.3, "lat": 30.4}
    return {
        "monthly": frame.to_dict(orient="records"),
        "global": _table("T-GLB-04"),
        "omnibus": _table("T-GLB-03"),
        "rainfall": _table("T-PAK-02"),
        "forecasts": _table("T-FCST-03"),
        "coords": coords,
    }


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB), **kwargs)

    def do_GET(self):
        if urlparse(self.path).path == "/api/dashboard":
            try:
                body = json.dumps(_payload(), allow_nan=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except Exception as exc:
                body = json.dumps({"error": str(exc)}).encode("utf-8")
                self.send_response(500)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(body)
            return
        if urlparse(self.path).path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def log_message(self, *_args):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Serve the Climate Domino web dashboard.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8501)
    args = parser.parse_args()
    print(f"Climate Domino web dashboard: http://{args.host}:{args.port}")
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()
