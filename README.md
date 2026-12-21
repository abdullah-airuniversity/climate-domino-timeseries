# From the Moon to the Kitchen?

**DS-473 — Testing the Evidence Along a Climate–Food Price Pathway**

This repository contains the complete research project, reproducible analysis pipeline, registered result tables and figures, interactive dashboards, final report, and university expo presentation. It tests proposed links among lunar cycles, ENSO, rainfall, crops, global food prices, Pakistan food CPI, and the SBP policy rate. The arrows are hypotheses, not established causal pathways. The analysis is observational and does not identify causal effects.

## Research summary and results

- **Lunar cycle and ENSO:** The primary six-bin test across 145 DJF winters (1871–2015) found −0.014 °C (p = 0.907, BH q = 0.907). A directional score had nominal p = 0.011 but did not pass correction (BH q = 0.088). This does not support a Moon-based ENSO forecast.
- **ENSO and regional rainfall:** 3 of 10 regional-season omnibus tests passed BH-FDR: Pampas summer (q = 0.014), Indonesia wet season (q = 0.017), and Southern Africa summer (q = 0.017). No pairwise contrast passed correction (0/20).
- **Pakistan rainfall:** Preceding-season RONI was associated with Rabi rainfall (+15.28 mm/°C, BH q = 0.034). Kharif had no significant slopes (0/8; national slope −10.37 mm/°C, q = 0.689). ENSO episode warnings were not reliable (0/8 corrected risk tests; false-alarm rates up to 53.3%).
- **Crops and commodities:** Annual crop tests found no corrected significant results in Pakistan or globally (0/18 in each group). ENSO-to-commodity tests found none after correction (0/65 prewhitened cross-correlations and 0/65 oil-controlled regressions).
- **Food CPI associations:** Prewhitened associations included SPI-3 at lag 10 (r = −0.267, q = 0.004), world wheat at lag 1 (r = 0.214, q = 0.049), and rice at lag 5 (r = −0.256, q = 0.004). These are not evidence of causal pass-through; the registered Granger tests did not pass five-link FDR correction.
- **Forecasting:** Climate-plus-controls SARIMAX improved on the weak seasonal-naive benchmark at 1, 3, and 6 months (MAE gains 11.96, 9.02, and 5.20 percentage points), but not at 12 months. It did not significantly outperform univariate SARIMA (0/4 corrected significant horizons), nor matched controls-only forecasts.
- **2022 event:** August 2022 had a +139.11 mm national rainfall anomaly. Food CPI averaged 39.59% over the event window versus a 15.09% seasonal-naive benchmark (+24.49 percentage points). Currency, energy, global price, and fiscal shocks overlapped, so this comparison does not attribute inflation to flooding.

Read [`report/story.md`](report/story.md) for the full evidence synthesis, [`report/report.md`](report/report.md) for the final report, [`STATUS.md`](STATUS.md) for project phase status, and [`DATA_BLOCKERS.md`](DATA_BLOCKERS.md) for data gaps and limitations. Results are also indexed in [`results/registry.json`](results/registry.json), with tables and figures under `results/`.

## Requirements

- Python 3.11 or newer
- Git (and Git LFS to fetch the large HadISST source file)
- The pinned packages in `requirements.txt`
- GNU Make is optional; the Python commands below also work directly

Some pipeline stages fetch or process large scientific datasets and may require substantial disk space and time. A few source series are manually sourced or incomplete; see `DATA_BLOCKERS.md` and `DECISIONS.md` before interpreting a missing result.

## Install and run

Run commands from the repository root. On Windows PowerShell:

```powershell
git lfs install
git lfs pull
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_all.py --dry-run
```

On macOS or Linux:

```bash
git lfs install
git lfs pull
python3.11 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run_all.py --dry-run
```

The dry run lists pipeline stages without executing them. To run the full ordered pipeline, use:

```powershell
.\.venv\Scripts\python.exe run_all.py
```

```bash
.venv/bin/python run_all.py
```

The runner checks stage outputs and skips verified stages. To force recomputation, add `--force`. To stop at a stage, pass `--through` and one stage name, for example `--through s09_forecasting`. Stages run in this order: setup/literature gate, ingest, clean/align, features, EDA, lag/Granger, VAR/IRF, Pakistan analyses, global analyses, forecasting, lunar analysis, story assets, report build. See `run_all.py` for the canonical list.

Useful Make targets (if GNU Make is installed):

```text
make test       Run pytest
make data       Run through data cleaning/alignment
make analysis   Run through global analysis
make models     Run through forecasting
make report     Build report through the final stage
make app        Start the Streamlit dashboard
make all        Run the full pipeline
```

Equivalent test command: `python -m pytest -q -p no:cacheprovider` using the project virtual environment’s Python.

## Dashboards

The primary Streamlit dashboard has seven pages and reads registered project outputs. Start it with `make app`, or run:

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

The custom HTML/CSS/JavaScript dashboard is in `dashboard/web/`. Serve it from the project root so its API can read generated results:

```powershell
.\.venv\Scripts\python.exe dashboard/web/serve.py --host 127.0.0.1 --port 8501
```

Then open <http://127.0.0.1:8501>. Use another port if Streamlit is already using 8501.

## Expo files

- [`DS-473_Expo.pptx`](DS-473_Expo.pptx) — presentation deck
- [`DS-473_Expo.pdf`](DS-473_Expo.pdf) — PDF backup for display and sharing
- `presentation/` and `deliverables/` — presentation source and packaged deliverables

## Repository map

| Path | Contents |
| --- | --- |
| `configs/` | Analysis settings, source definitions, and configuration |
| `data/raw/` | Downloaded source datasets; treat these as immutable inputs |
| `data/interim/`, `data/processed/` | Intermediate and aligned analysis data |
| `src/climate_domino/` | Shared project code and utilities |
| `pipelines/`, `run_all.py` | Ordered analysis stages and runner |
| `results/tables/`, `results/figures/` | Tabular results and exported figures |
| `results/registry.json` | Result registry with inputs, parameters, and output paths |
| `dashboard/` | Streamlit and custom web dashboards |
| `report/`, `docs/` | Research narrative, report, references, and documentation |
| `tests/` | Automated test suite |
| `presentation/`, `deliverables/` | Expo materials and deliverables |

## Reproducibility and interpretation

Use the same checked-in configuration and pinned dependencies when rerunning. Pipeline outputs are recorded in `results/registry.json`; project status and verification notes are in `STATUS.md` and `logs/verification_log.md`. Raw inputs and registered outputs are included where practical; Git LFS stores `data/raw/HadISST_sst.nc.gz` because it exceeds GitHub’s ordinary per-file limit.

Key limits include the coarse 0.5° GPCC rainfall grid; seven missing PBS monthly item-price annexures (2022-07 through 2022-12 and 2024-02); Pakistan food CPI coverage beginning in 2008-07; limited power in annual drought/flood crop comparisons; short and diagnostically weak VAR residuals; and fewer than eight effective lunar nodal cycles in the main SST sample. None of the reported associations establishes causation. See `DECISIONS.md`, `DATA_BLOCKERS.md`, and the full report for definitions and details.

## License and data provenance

No software license is currently declared. Source datasets retain their original providers’ terms and citations; see `LITERATURE.md`, `report/references.bib`, data manifests, and source metadata before redistributing raw data.
