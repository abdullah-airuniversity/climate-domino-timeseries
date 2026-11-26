import ast
from pathlib import Path

from streamlit.testing.v1 import AppTest

from dashboard.components.data_loader import load_monthly_master, load_registered_table, load_registry
from dashboard.pages import (
    p01_story,
    p02_explorer,
    p03_moon_clock,
    p04_domino_simulator,
    p05_forecast,
    p06_findings,
    p07_global_map,
)

ROOT = Path(__file__).resolve().parents[1]
DASHBOARD_DIR = ROOT / "dashboard"


def test_dashboard_architecture_boundaries() -> None:
    forbidden_prefixes = ("pipelines", "notebooks", "climate_domino.reporting")
    for py_file in DASHBOARD_DIR.rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith(forbidden_prefixes), f"Forbidden import {alias.name} in {py_file}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith(forbidden_prefixes), f"Forbidden import {node.module} in {py_file}"


def test_dashboard_data_loader_read_only_and_graceful_missing(tmp_path: Path) -> None:
    reg = load_registry(ROOT)
    assert "results" in reg and "S-STORY-01" in reg["results"]
    assert load_monthly_master(ROOT) is not None
    assert load_registered_table("DOES-NOT-EXIST", ROOT) is None
    assert load_monthly_master(tmp_path) is None


def test_dashboard_app_and_all_seven_pages_render_without_exception() -> None:
    app_at = AppTest.from_file(str(DASHBOARD_DIR / "app.py"), default_timeout=20).run()
    assert not app_at.exception

    page_files = [
        "p01_story.py",
        "p02_explorer.py",
        "p03_moon_clock.py",
        "p04_domino_simulator.py",
        "p05_forecast.py",
        "p06_findings.py",
        "p07_global_map.py",
    ]
    for page_name in page_files:
        at = AppTest.from_file(str(DASHBOARD_DIR / "pages" / page_name), default_timeout=20).run()
        assert not at.exception, f"Page {page_name} raised an exception: {at.exception}"


def test_dashboard_pages_handle_missing_data_gracefully(tmp_path: Path) -> None:
    for mod in (p01_story, p02_explorer, p03_moon_clock, p04_domino_simulator, p05_forecast, p06_findings, p07_global_map):
        mod.render(tmp_path)
