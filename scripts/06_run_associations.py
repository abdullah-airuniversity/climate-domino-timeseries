"""Run the ordered pipeline through Phase 5 stationarity and association diagnostics."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="Rebuild eligible prerequisite stages and Phase 5 outputs")
    args = parser.parse_args()
    command = [sys.executable, str(ROOT / "run_all.py"), "--through", "s05_stationarity_lag_granger"]
    if args.force:
        command.append("--force")
    return subprocess.run(command, cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
