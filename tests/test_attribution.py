"""Lagged correlation of upstream stretches with the hotspot."""

import numpy as np
import pandas as pd
import pytest

from aquasis.attribution import (COLUMNS, all_same_pass, best_lag, hotspot_series,
                                 rank_upstream)

GRID = pd.date_range("2025-01-01", periods=60, freq="5D")


def wave(shift=0, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(len(GRID) + 10)
    base = 0.3 + 0.2 * np.sin(t / 3.0) + rng.normal(0, 0.01, len(t))
    return pd.Series(base[10 - shift: 10 - shift + len(GRID)], index=GRID)


def test_hotspot_is_the_mean_and_missing_when_any_part_is_missing():
    wide = pd.DataFrame({"A": [0.2, 0.4, np.nan], "B": [0.4, 0.6, 0.5]})
    out = hotspot_series(wide, ["A", "B"])
    assert out.iloc[0] == pytest.approx(0.3) and out.iloc[1] == pytest.approx(0.5)
    assert np.isnan(out.iloc[2])


def test_best_lag_finds_a_known_lead():
    target = wave()
    upstream = target.shift(-2)  # upstream today = hotspot in 10 days
    lag, r, n = best_lag(upstream, target)
    assert lag == 10 and r == pytest.approx(1.0) and n >= 10


def test_best_lag_same_pass():
    target = wave(seed=1)
    lag, r, _ = best_lag(target + 0.05, target)
    assert lag == 0 and r == pytest.approx(1.0)


def test_best_lag_skips_flat_or_short_series():
    target = wave()
    assert best_lag(pd.Series(0.1, index=GRID), target) is None
    assert best_lag(target.iloc[:5], target) is None


def test_rank_upstream_only_uses_stretches_above_the_hotspot():
    st = pd.DataFrame({"stretch_id": ["S1", "S2", "S3", "H1", "H2"], "order": [1, 2, 3, 4, 5],
                       "place": list("abcde"), "jurisdiction": ["X", "X", "Y", "Y", "Y"]})
    target = wave(seed=3)
    wide = pd.DataFrame({"S1": wave(seed=9), "S2": target.shift(-1), "S3": target * 0.5 + 0.1,
                         "H1": target, "H2": target})
    att = rank_upstream(wide, st, ["H1", "H2"])
    assert list(att.columns) == COLUMNS
    assert set(att["stretch_id"]) <= {"S1", "S2", "S3"}
    assert att.iloc[0]["stretch_id"] in {"S2", "S3"}
    assert att["r"].is_monotonic_decreasing
    assert att.set_index("stretch_id").loc["S2", "best_lag_days"] == 5


def test_rank_upstream_with_nothing_to_rank_returns_an_empty_table():
    st = pd.DataFrame({"stretch_id": ["H1"], "order": [1], "place": ["a"], "jurisdiction": ["X"]})
    att = rank_upstream(pd.DataFrame({"H1": wave()}), st, ["H1"])
    assert att.empty and list(att.columns) == COLUMNS
    assert not all_same_pass(att)


def test_all_same_pass(attribution):
    assert all_same_pass(attribution)
    led = attribution.copy()
    led.loc[0, "best_lag_days"] = 5
    assert not all_same_pass(led)
