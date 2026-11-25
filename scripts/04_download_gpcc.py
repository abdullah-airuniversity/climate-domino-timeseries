"""Download and MD5-verify GPCC v2025 0.5-degree monthly rainfall archives (1981-01 to 2026-08)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from climate_domino.config import load_settings
from climate_domino.data.sources.gpcc import download_gpcc_archive


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    settings = load_settings(ROOT)
    dataset_cfg = settings.datasets["gpcc_v2025"]
    out_dir = settings.root / dataset_cfg["raw_directory"]
    paths = download_gpcc_archive(dataset_cfg, out_dir, force=args.force, workers=args.workers)
    total_bytes = sum(p.stat().st_size for p in paths)
    print(f"Verified {len(paths)} GPCC archives ({total_bytes / (1024**3):.3f} GiB) in {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
