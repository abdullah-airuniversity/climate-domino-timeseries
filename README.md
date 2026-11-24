# From the Moon to the Kitchen

DS-473 time-series project investigating global climate, agriculture, food prices and inflation, with a detailed Pakistan case study. The proposal scope is retained.

## Setup
Python 3.11+. GNU Make is required for the project targets in `Makefile`. Install dependencies from `requirements.txt`, then run `make test` and `python run_all.py --dry-run`. Data acquisition starts only after the Phase 0 gate.

## Layout
`configs/` holds settings and dataset metadata; `src/climate_domino/` holds library code; `pipelines/` orchestrates stages; `data/raw/` is immutable; `results/` contains registered outputs; `report/` contains the final narrative.

## Reproducibility
Use `python run_all.py` to execute approved stages in order. Stages currently establish contracts and intentionally block data-dependent work until Phase 0 passes. See STATUS.md, DATA_BLOCKERS.md, and logs/verification_log.md.
