"""Read-only loaders for the app: data/processed and outputs only, never Earth Engine."""

import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import config  # noqa: E402


def _mtime(path):
    return path.stat().st_mtime if path.exists() else 0.0


@st.cache_data(show_spinner=False)
def _read_geo(path_str, mtime):
    return gpd.read_file(path_str).sort_values("order").reset_index(drop=True)


@st.cache_data(show_spinner=False)
def _read_cov(path_str, mtime):
    df = pd.read_parquet(path_str)
    df["date"] = pd.to_datetime(df["date"])
    return df


@st.cache_data(show_spinner=False)
def _read_json(path_str, mtime):
    return json.loads(Path(path_str).read_text(encoding="utf-8"))


def stretches():
    p = config.STRETCHES_GEOJSON
    return _read_geo(str(p), _mtime(p)) if p.exists() else None


def centrelines():
    p = config.CENTRELINES_GEOJSON
    return _read_geo(str(p), _mtime(p)) if p.exists() else None


def coverage():
    """Real coverage.parquet if it exists, else the mock. Returns (frame, is_sample)."""
    real, mock = config.COVERAGE_PARQUET, config.COVERAGE_MOCK_PARQUET
    if real.exists():
        return _read_cov(str(real), _mtime(real)), False
    if mock.exists():
        return _read_cov(str(mock), _mtime(mock)), True
    return None, False


def model_metrics():
    p = config.MODEL_METRICS_JSON
    return _read_json(str(p), _mtime(p)) if p.exists() else None


def forecast():
    p = config.FORECAST_CSV
    if not p.exists():
        return None
    df = pd.read_csv(p, parse_dates=["base_date", "forecast_date"])
    return df


def attribution():
    p = config.ATTRIBUTION_CSV
    return pd.read_csv(p) if p.exists() else None


def briefs():
    p = config.BRIEFS_JSON
    return _read_json(str(p), _mtime(p)) if p.exists() else None


def fmt_date(d):
    d = pd.Timestamp(d)
    return f"{d.day} {d:%b %Y}"
