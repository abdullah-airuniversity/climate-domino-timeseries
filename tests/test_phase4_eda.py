from pathlib import Path
import json

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from climate_domino.analysis.decomposition import stl_components
from climate_domino.config import load_settings
from pipelines.s04_eda import OUTPUTS, check

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def test_stl_components_preserve_monthly_series_and_additive_identity() -> None:
    dates = pd.Series(pd.date_range("2000-01-01", periods=72, freq="MS"))
    values = pd.Series(10.0 + np.arange(72) * 0.1 + np.sin(np.arange(72) * 2 * np.pi / 12))
    parts = stl_components(dates, values, period=12, minimum_observations=36)
    assert len(parts) == 72
    assert parts.date.equals(dates)
    assert np.allclose(parts.observed, parts.trend + parts.seasonal + parts.remainder, atol=1e-8)


def test_stl_rejects_internal_gaps_instead_of_filling() -> None:
    dates = pd.Series(pd.date_range("2000-01-01", periods=60, freq="MS"))
    values = pd.Series(np.arange(60, dtype=float))
    values.iloc[30] = np.nan
    with pytest.raises(ValueError, match="internal missing"):
        stl_components(dates, values, period=12, minimum_observations=36)


def test_phase4_contract_has_six_tables_ten_figures_and_registry() -> None:
    settings = load_settings(ROOT)
    assert check(settings)
    for rel in OUTPUTS:
        path = ROOT / rel
        assert path.is_file() and path.stat().st_size > 0

    registry = json.loads((RESULTS / "registry.json").read_text(encoding="utf-8"))["results"]
    figure_ids = settings.analysis["eda"]["figure_ids"]
    assert len(figure_ids) == 10
    for result_id in figure_ids:
        item = registry[result_id]
        assert item["kind"] == "figure"
        assert item["stage"] == "s04_eda"
        assert item["params"]["dpi"] == 300
        assert item["params"]["source_note"]
        assert item["params"]["takeaway"]
        with Image.open(ROOT / item["payload"]) as image:
            assert image.format == "PNG"
            assert image.info["dpi"][0] >= 299

    for result_id in (f"T-EDA-{i:02d}" for i in range(1, 7)):
        assert registry[result_id]["kind"] == "table"
        table = pd.read_csv(ROOT / registry[result_id]["payload"])
        assert len(table) > 0


def test_extrema_review_retains_spi_wet_extreme_and_documents_context() -> None:
    frame = pd.read_csv(RESULTS / "tables" / "eda_extreme_observations.csv")
    spi_max = frame[(frame.variable == "spi_3") & (frame.extreme == "maximum")]
    assert len(spi_max) == 1
    assert spi_max.iloc[0].date_or_year == "2022-08"
    assert 3.5 < spi_max.iloc[0].value < 4.0
    assert "retained" in spi_max.iloc[0].review_note
