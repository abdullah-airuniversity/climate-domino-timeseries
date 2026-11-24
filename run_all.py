"""Ordered stage runner with dry-run support."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from climate_domino.config import load_settings
STAGES = ["s00_setup_literature","s01_ingest","s02_clean_align","s03_features","s04_eda","s05_stationarity_lag_granger","s06_var_irf","s07_pakistan_modules","s08_global_module","s09_forecasting","s10_lunar","s11_story_assets","s12_build_report"]
def main() -> int:
    parser=argparse.ArgumentParser(); parser.add_argument("--dry-run",action="store_true"); parser.add_argument("--force",action="store_true"); parser.add_argument("--through",choices=STAGES); args=parser.parse_args()
    load_settings()
    selected=STAGES[:STAGES.index(args.through)+1] if args.through else STAGES
    if args.dry_run:
        print("\n".join(selected)); return 0
    raise SystemExit("Phase 0 gate is not passed; data stages are blocked.")
if __name__ == "__main__": raise SystemExit(main())
