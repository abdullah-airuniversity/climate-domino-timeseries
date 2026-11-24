.PHONY: test data features analysis models report app all
test:
	python -m pytest -q -p no:cacheprovider
data:
	python run_all.py --through s02_clean_align
features:
	python run_all.py --through s03_features
analysis:
	python run_all.py --through s08_global_module
models:
	python run_all.py --through s09_forecasting
report:
	python run_all.py --through s12_build_report
app:
	python -m streamlit run dashboard/app.py
all:
	python run_all.py
