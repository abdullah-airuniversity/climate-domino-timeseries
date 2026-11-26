"""Ordered stage runner with dry-run support."""
import argparse
import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from climate_domino.config import load_settings

STAGES = [
    "s00_setup_literature",
    "s01_ingest",
    "s02_clean_align",
    "s03_features",
    "s04_eda",
    "s05_stationarity_lag_granger",
    "s06_var_irf",
    "s07_pakistan_modules",
    "s08_global_module",
    "s09_forecasting",
    "s10_lunar",
    "s11_story_assets",
    "s12_build_report",
]
ACTIVE_STAGES = {"s01_ingest", "s02_clean_align", "s03_features", "s04_eda", "s05_stationarity_lag_granger", "s06_var_irf", "s07_pakistan_modules", "s08_global_module", "s09_forecasting", "s10_lunar", "s11_story_assets", "s12_build_report"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--through", choices=STAGES)
    args = parser.parse_args()
    settings = load_settings(ROOT)
    selected = STAGES[: STAGES.index(args.through) + 1] if args.through else STAGES
    if args.dry_run:
        print("\n".join(selected))
        return 0
    for stage_name in selected:
        if stage_name == "s00_setup_literature":
            continue
        if stage_name not in ACTIVE_STAGES:
            raise SystemExit(f"Stage {stage_name} is gated until its prerequisite phase gate passes.")
        mod = importlib.import_module(f"pipelines.{stage_name}")
        if args.force or not mod.check(settings):
            print(f"Running {stage_name}...")
            mod.run(settings)
        else:
            print(f"Skipping {stage_name} (already verified).")
        if not mod.check(settings):
            raise SystemExit(f"Stage {stage_name} failed post-run check.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
