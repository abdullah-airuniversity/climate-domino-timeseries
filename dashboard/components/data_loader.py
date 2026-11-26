"""Read-only data and registry loader for the Streamlit dashboard.

Reads only from results/registry.json, data/processed/, and registered payloads.
Never imports from pipelines, notebooks, or report rendering internals, and never
writes to project data/ or results/ directories.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = ROOT / "results" / "registry.json"
MONTHLY_PARQUET = ROOT / "data" / "processed" / "monthly_master.parquet"
ANNUAL_PARQUET = ROOT / "data" / "processed" / "annual_master.parquet"


@st.cache_data(show_spinner=False)
def load_registry(root: Path = ROOT) -> dict[str, Any]:
    """Load results/registry.json as a read-only dictionary."""
    path = root / "results" / "registry.json"
    if not path.is_file():
        return {"schema_version": 1, "results": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def get_entry(result_id: str, root: Path = ROOT) -> dict[str, Any] | None:
    """Return a single registry entry by ID, or None if unavailable."""
    reg = load_registry(root)
    return reg.get("results", {}).get(result_id)


@st.cache_data(show_spinner=False)
def load_registered_table(result_id: str, root: Path = ROOT) -> pd.DataFrame | None:
    """Load a registered CSV table by result ID; return None if missing."""
    entry = get_entry(result_id, root)
    if not entry:
        return None
    path = root / str(entry.get("payload", ""))
    if not path.is_file():
        return None
    return pd.read_csv(path)


@st.cache_data(show_spinner=False)
def load_registered_json(result_id: str, root: Path = ROOT) -> dict[str, Any] | None:
    """Load a registered JSON artifact by result ID; return None if missing."""
    entry = get_entry(result_id, root)
    if not entry:
        return None
    path = root / str(entry.get("payload", ""))
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_registered_text(result_id: str, root: Path = ROOT) -> str | None:
    """Load a registered markdown/text artifact by result ID; return None if missing."""
    entry = get_entry(result_id, root)
    if not entry:
        return None
    path = root / str(entry.get("payload", ""))
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8")


@st.cache_data(show_spinner=False)
def load_monthly_master(root: Path = ROOT) -> pd.DataFrame | None:
    """Load processed monthly_master.parquet; return None if missing."""
    path = root / "data" / "processed" / "monthly_master.parquet"
    if not path.is_file():
        return None
    df = pd.read_parquet(path)
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values("date").reset_index(drop=True)


def render_unavailable(title: str, detail: str) -> None:
    """Render a clean unavailable-state notice instead of crashing."""
    st.warning(f"**{title} unavailable:** {detail}")
