# From the Moon to the Kitchen

DS-473 time-series project investigating global climate, agriculture, food prices and inflation, with a detailed Pakistan case study. The proposal scope is retained.

## Setup
Python 3.11+. GNU Make is required for the project targets in `Makefile`. From the repository root, create the project environment with `python -m venv .venv`, install exact dependencies with `.venv/Scripts/python.exe -m pip install -r requirements.txt` on Windows (or `.venv/bin/python -m pip install -r requirements.txt` on macOS/Linux), then run `make test` and `.venv/Scripts/python.exe run_all.py --dry-run` on Windows (or `.venv/bin/python run_all.py --dry-run` on macOS/Linux). Data acquisition starts only after the Phase 0 gate.

## Layout
`configs/` holds settings and dataset metadata; `src/climate_domino/` holds library code; `pipelines/` orchestrates stages; `data/raw/` is immutable; `results/` contains registered outputs; `report/` contains the final narrative.

## Reproducibility
Use `python run_all.py` to execute the data, feature, analysis, story, and report-audit stages in order. The Streamlit dashboard reads the registered outputs. To rebuild from locally available raw data, install the pinned dependencies and run the ordered pipeline; missing manual sources remain explicitly documented in DATA_BLOCKERS.md. See STATUS.md and logs/verification_log.md for gate results.
