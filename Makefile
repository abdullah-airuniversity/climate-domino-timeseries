.PHONY: test data features eda associations var analysis models report app all
ifeq ($(OS),Windows_NT)
PYTHON ?= .venv/Scripts/python.exe
else
PYTHON ?= .venv/bin/python
endif
test:
	$(PYTHON) -m pytest -q -p no:cacheprovider
data:
	$(PYTHON) run_all.py --through s02_clean_align
features:
	$(PYTHON) run_all.py --through s03_features
eda:
	$(PYTHON) scripts/05_run_eda.py
associations:
	$(PYTHON) scripts/06_run_associations.py
var:
	$(PYTHON) scripts/07_run_var.py
analysis:
	$(PYTHON) run_all.py --through s08_global_module
models:
	$(PYTHON) run_all.py --through s09_forecasting
report:
	$(PYTHON) run_all.py --through s12_build_report
app:
	$(PYTHON) -m streamlit run dashboard/app.py
all:
	$(PYTHON) run_all.py
