"""Biomass arithmetic and Earth Engine pixel sums to coverage rows."""

import pandas as pd
import pytest

from aquasis.biomass import biogas_m3, tonnes_for_stretch, wet_tonnes
from aquasis.coverage_math import COLUMNS, channel_coverage, keep_valid, to_frame


def test_wet_tonnes_and_biogas():
    assert wet_tonnes(10_000, 3.8) == pytest.approx(38.0)  # 1 ha at 38 t/ha
    assert tonnes_for_stretch(0.5, 20_000, 3.8) == pytest.approx(38.0)
    assert biogas_m3(38.0, 17) == 650  # 646 rounded to 10 m3
    assert biogas_m3(0, 17) == 0


def test_to_frame_computes_fractions_and_area():
    rows = [
        {"date": "2025-03-02", "stretch_id": "RV-02", "total": 400, "valid": 300, "floating": 75},
        {"date": "2025-03-02", "stretch_id": "RV-01", "total": 0, "valid": 0, "floating": 0},
        {"date": "2025-03-01", "stretch_id": "RV-01", "total": 100, "valid": "100", "floating": None},
    ]
    df = to_frame(rows)
    assert list(df.columns) == COLUMNS
    assert df["date"].is_monotonic_increasing
    first = df.iloc[0]
    assert first["stretch_id"] == "RV-01" and first["pct"] == 0.0 and first["valid_pixel_frac"] == 1.0
    r2 = df[(df["stretch_id"] == "RV-02")].iloc[0]
    assert r2["valid_pixel_frac"] == pytest.approx(0.75)
    assert r2["pct"] == pytest.approx(0.25)
    assert r2["floating_m2"] == pytest.approx(7_500.0)
    empty_stretch = df[(df["stretch_id"] == "RV-01") & (df["date"] == "2025-03-02")].iloc[0]
    assert empty_stretch["valid_pixel_frac"] == 0.0 and empty_stretch["pct"] == 0.0


def test_to_frame_empty():
    df = to_frame([])
    assert df.empty and list(df.columns) == COLUMNS


def test_keep_valid_drops_cloudy_stretch_passes():
    df = pd.DataFrame({"date": pd.to_datetime(["2025-01-02", "2025-01-01", "2025-01-01"]),
                       "stretch_id": ["A", "B", "A"], "pct": [0.1, 0.2, 0.3],
                       "valid_pixel_frac": [0.6, 0.59, 0.9], "floating_m2": [1, 2, 3]})
    kept = keep_valid(df)
    assert kept["valid_pixel_frac"].min() >= 0.6
    assert kept[["date", "stretch_id"]].astype(str).values.tolist() == [
        ["2025-01-01", "A"], ["2025-01-02", "A"]]
    assert kept.index.tolist() == [0, 1]


def test_channel_coverage_weights_by_clear_area():
    day = pd.DataFrame({"floating_m2": [1_000.0, 0.0], "valid_pixel_frac": [0.5, 1.0],
                        "area_m2": [4_000.0, 8_000.0]})
    assert channel_coverage(day) == pytest.approx(1_000 / (2_000 + 8_000))
    assert channel_coverage(day.iloc[0:0]) == 0.0
