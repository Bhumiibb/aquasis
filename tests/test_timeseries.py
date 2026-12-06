"""Season labels, season windows, the 5-day grid and gap-aware resampling."""

import numpy as np
import pandas as pd
import pytest

from aquasis.timeseries import (grid_for, month_ranges, resample, season_of, season_window,
                                season_wraps, wide_series)

PUNE_MONTHS = (10, 11, 12, 1, 2, 3, 4, 5)
CALENDAR_MONTHS = (1, 2, 3, 4, 5)


@pytest.mark.parametrize("day, season", [
    ("2024-10-01", 2025), ("2024-12-31", 2025), ("2025-01-01", 2025), ("2025-05-31", 2025),
    ("2025-07-15", 2025), ("2025-10-02", 2026),
])
def test_pune_season_is_labelled_by_the_year_it_ends(day, season):
    assert season_of(pd.Timestamp(day), PUNE_MONTHS) == season


def test_season_inside_one_year():
    assert not season_wraps(CALENDAR_MONTHS)
    assert season_of(pd.Timestamp("2025-11-30"), CALENDAR_MONTHS) == 2025


def old_pune_window(d):
    """The window the chart used before the refactor (Pune only)."""
    y = d.year if d.month >= 10 else d.year - 1
    return pd.Timestamp(y, 10, 1), pd.Timestamp(y + 1, 5, 31)


def test_season_window_matches_the_old_pune_window():
    for d in pd.date_range("2019-01-01", "2026-12-31", freq="9D"):
        assert season_window(d, PUNE_MONTHS) == old_pune_window(d), d


def test_season_window_inside_one_year():
    assert season_window("2025-03-10", CALENDAR_MONTHS) == (pd.Timestamp("2025-01-01"),
                                                            pd.Timestamp("2025-05-31"))


@pytest.mark.parametrize("months, ranges", [
    (PUNE_MONTHS, [(1, 5), (10, 12)]),
    ([11, 12, 1, 2, 3, 4], [(1, 4), (11, 12)]),
    ([6], [(6, 6)]),
    (range(1, 13), [(1, 12)]),
    ([1, 3, 5], [(1, 1), (3, 3), (5, 5)]),
])
def test_month_ranges(months, ranges):
    assert month_ranges(months) == ranges


def test_grid_ends_on_the_latest_pass_in_5_day_steps():
    dates = pd.Series(pd.to_datetime(["2025-01-03", "2025-02-11", "2025-03-01"]))
    grid = grid_for(dates)
    assert grid[-1] == pd.Timestamp("2025-03-01")
    assert (grid[1:] - grid[:-1]).days.unique().tolist() == [5]
    assert grid[0] >= dates.min()


def series(pairs):
    idx = pd.to_datetime([d for d, _ in pairs])
    return pd.Series([v for _, v in pairs], index=idx)


def test_resample_interpolates_short_gaps_only():
    obs = series([("2025-01-01", 0.1), ("2025-01-11", 0.3),   # 10-day gap: filled
                  ("2025-02-10", 0.5)])                       # 30-day gap: not filled
    grid = pd.date_range("2025-01-01", "2025-02-10", freq="5D")
    out = resample(obs, grid, PUNE_MONTHS)
    assert out[pd.Timestamp("2025-01-01")] == pytest.approx(0.1)
    assert out[pd.Timestamp("2025-01-06")] == pytest.approx(0.2)
    assert out[pd.Timestamp("2025-01-11")] == pytest.approx(0.3)
    assert np.isnan(out[pd.Timestamp("2025-01-21")])
    assert out[pd.Timestamp("2025-02-10")] == pytest.approx(0.5)  # exact pass always kept


def test_resample_never_joins_two_seasons():
    obs = series([("2025-05-29", 0.4), ("2025-10-01", 0.1)])  # 125 days apart
    grid = pd.date_range("2025-05-29", "2025-10-01", freq="5D")
    out = resample(obs, grid, PUNE_MONTHS, max_gap_days=365)
    assert out.notna().sum() == 2


def test_resample_empty():
    grid = pd.date_range("2025-01-01", periods=3, freq="5D")
    assert resample(pd.Series(dtype=float), grid, PUNE_MONTHS).isna().all()


def test_wide_series_has_one_column_per_stretch(coverage, stretches, template):
    grid = grid_for(coverage["date"])
    wide = wide_series(coverage, stretches["stretch_id"], grid, template.dry_months)
    assert list(wide.columns) == stretches["stretch_id"].tolist()
    assert wide.index.equals(grid)
    assert wide.notna().any().all()
