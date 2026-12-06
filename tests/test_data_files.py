"""The committed data and outputs for the active region (Pune by default): schema, ranges,
and a regression check that the attribution reproduces from coverage.parquet."""

import json

import geopandas as gpd
import pandas as pd
import pytest

import config
from aquasis.attribution import rank_upstream
from aquasis.brief_rules import validate
from aquasis.coverage_math import COLUMNS
from aquasis.timeseries import grid_for, wide_series

REGION = config.REGION
needs = pytest.mark.skipif(not config.STRETCHES_GEOJSON.exists(),
                           reason="run src/channel.py first")


@pytest.fixture(scope="module")
def stretches():
    return gpd.read_file(config.STRETCHES_GEOJSON).sort_values("order").reset_index(drop=True)


@pytest.fixture(scope="module")
def coverage():
    path = config.COVERAGE_PARQUET if config.COVERAGE_PARQUET.exists() \
        else config.COVERAGE_MOCK_PARQUET
    df = pd.read_parquet(path)
    df["date"] = pd.to_datetime(df["date"])
    return df


@needs
def test_stretches(stretches):
    ids = stretches["stretch_id"].tolist()
    assert ids == [REGION.stretch_id(i) for i in range(len(ids))]
    assert stretches["order"].tolist() == list(range(1, len(ids) + 1))
    assert set(stretches["jurisdiction"]) <= {j.name for j in REGION.jurisdictions}
    assert all(sid in ids for sid in REGION.hotspot_ids)
    assert (stretches["area_m2"] > 0).all() and stretches["is_sangam"].sum() <= 1
    for sid, body in zip(ids, stretches["jurisdiction"]):
        assert REGION.jurisdiction_for(sid) == body


@needs
def test_centrelines_match_stretches(stretches):
    lines = gpd.read_file(config.CENTRELINES_GEOJSON)
    assert sorted(lines["stretch_id"]) == sorted(stretches["stretch_id"])
    assert set(lines.geometry.geom_type) <= {"LineString", "MultiLineString"}


@needs
def test_coverage(coverage, stretches):
    assert list(coverage.columns) == COLUMNS
    assert coverage["pct"].between(0, 1).all()
    assert (coverage["valid_pixel_frac"] >= 0.6).all()
    assert set(coverage["stretch_id"]) <= set(stretches["stretch_id"])
    assert set(coverage["date"].dt.month) <= set(REGION.dry_months)
    assert not coverage.duplicated(["date", "stretch_id"]).any()


@needs
@pytest.mark.skipif(not config.ATTRIBUTION_CSV.exists(), reason="run src/analysis.py first")
def test_attribution_reproduces_from_coverage(coverage, stretches):
    st = stretches[["stretch_id", "order", "place", "jurisdiction"]]
    grid = grid_for(coverage["date"])
    wide = wide_series(coverage, st["stretch_id"], grid, REGION.dry_months)
    fresh = rank_upstream(wide, st, list(REGION.hotspot_ids))
    saved = pd.read_csv(config.ATTRIBUTION_CSV)
    pd.testing.assert_frame_equal(fresh.reset_index(drop=True), saved, check_dtype=False)


@pytest.mark.skipif(not config.FORECAST_CSV.exists(), reason="run src/analysis.py first")
def test_forecast_file():
    fc = pd.read_csv(config.FORECAST_CSV, parse_dates=["base_date", "forecast_date"])
    assert fc["pct_forecast"].between(0, 1).all()
    assert ((fc["forecast_date"] - fc["base_date"]).dt.days == 14).all()
    crosses = (fc["pct_current"] < config.ACTION_LINE) & (fc["pct_forecast"] >= config.ACTION_LINE)
    assert (fc["crosses_action_line"] == crosses).all()


@pytest.mark.skipif(not config.BRIEFS_JSON.exists(), reason="run src/brief.py first")
def test_saved_brief_meets_the_contract():
    brief = json.loads(config.BRIEFS_JSON.read_text(encoding="utf-8"))
    validate(brief, brief["facts"], REGION)


@pytest.mark.skipif(not config.MODEL_METRICS_JSON.exists(), reason="run the pipeline first")
def test_model_metrics():
    m = json.loads(config.MODEL_METRICS_JSON.read_text(encoding="utf-8"))
    assert m["classifier_used"] in ("rf", "ndvi_rule")
    f = m.get("forecast")
    if f:
        assert f["mae_xgb_pts"] >= 0 and isinstance(f["beats_persistence"], bool)
