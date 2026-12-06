"""Shared fixtures: the two region profiles and a small synthetic river.

The synthetic river uses the template profile (ids RV-01 to RV-10, two bodies, hotspot
RV-09 and RV-10), so the tests also prove that nothing depends on Pune.
"""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from aquasis.region import load_region


@pytest.fixture(scope="session")
def pune():
    return load_region("pune")


@pytest.fixture(scope="session")
def template():
    return load_region("template")


@pytest.fixture
def cfg():
    """The few config values the page and the brief use."""
    return SimpleNamespace(ACTION_LINE=0.40, WET_KG_PER_M2=3.8, BIOGAS_M3_PER_T=17, ROOT=None)


@pytest.fixture
def stretches(template):
    """Ten 1 km stretches of the template river, upstream to downstream."""
    rows = []
    for i in range(10):
        sid = template.stretch_id(i)
        rows.append(dict(stretch_id=sid, order=i + 1, place=f"Place {i + 1}",
                         jurisdiction=template.jurisdiction_for(sid), area_m2=50_000.0,
                         length_m=1000.0, is_sangam=(i == 4)))
    return pd.DataFrame(rows)


@pytest.fixture
def coverage(stretches):
    """Two dry seasons of passes every 5 days; coverage rises downstream."""
    dates = list(pd.date_range("2024-01-05", "2024-04-25", freq="5D")) + \
        list(pd.date_range("2024-11-04", "2025-03-29", freq="5D"))
    rng = np.random.default_rng(1)
    rows = []
    for d in dates:
        season = np.sin(np.pi * ((d.dayofyear + 60) % 365) / 200) ** 2
        for s in stretches.itertuples():
            pct = float(np.clip(0.05 + 0.06 * s.order * season + rng.normal(0, 0.01), 0, 1))
            rows.append(dict(date=d, stretch_id=s.stretch_id, pct=round(pct, 4),
                             valid_pixel_frac=0.9, floating_m2=round(pct * s.area_m2 * 0.9, 1)))
    return pd.DataFrame(rows)


@pytest.fixture
def forecast(stretches, coverage):
    """forecast.csv rows from the latest pass: RV-08 crosses the 40% line."""
    base = coverage["date"].max()
    rows = []
    for s in stretches.itertuples():
        cur = 0.03 * s.order
        fc = cur + (0.2 if s.stretch_id == "RV-08" else 0.01)
        rows.append(dict(stretch_id=s.stretch_id, base_date=base,
                         forecast_date=base + pd.Timedelta(days=14), pct_current=cur,
                         pct_forecast=round(fc, 4),
                         crosses_action_line=bool(cur < 0.4 <= fc)))
    return pd.DataFrame(rows)


@pytest.fixture
def attribution(stretches):
    """attribution.csv rows: every upstream stretch peaks on the same pass."""
    rows = []
    for s in stretches[stretches["order"] < 9].itertuples():
        rows.append(dict(stretch_id=s.stretch_id, place=s.place, jurisdiction=s.jurisdiction,
                         best_lag_days=0, r=round(0.3 + 0.05 * s.order, 3), n=40))
    return pd.DataFrame(rows).sort_values("r", ascending=False).reset_index(drop=True)
