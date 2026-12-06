"""Dry-season labels, the 5-day analysis grid and gap-aware resampling. No I/O."""

import numpy as np
import pandas as pd

STEP_DAYS = 5
MAX_GAP_DAYS = 15


def season_wraps(dry_months):
    """True when the season runs across the new year, e.g. Oct-May."""
    return dry_months[0] > dry_months[-1]


def season_of(d, dry_months):
    """Season label for date d.

    A season that wraps the new year is labelled by the year it ends in, so for Pune's
    Oct-May season, October 2024 to May 2025 is season 2025. A season inside one
    calendar year is labelled by that year.
    """
    if season_wraps(dry_months) and d.month >= dry_months[0]:
        return d.year + 1
    return d.year


def season_window(d, dry_months):
    """(first day, last day) of the dry season that contains (or last ended before) d."""
    d = pd.Timestamp(d)
    first, last = dry_months[0], dry_months[-1]
    end_year = season_of(d, dry_months)
    start_year = end_year - 1 if season_wraps(dry_months) else end_year
    start = pd.Timestamp(year=start_year, month=first, day=1)
    end = pd.Timestamp(year=end_year, month=last, day=1) + pd.offsets.MonthEnd(0)
    return start, end


def month_ranges(months):
    """Contiguous runs of calendar months as inclusive (first, last) pairs, January first.

    [10, 11, 12, 1, 2, 3, 4, 5] -> [(1, 5), (10, 12)]
    """
    ms = sorted(set(int(m) for m in months))
    runs = []
    for m in ms:
        if runs and m == runs[-1][1] + 1:
            runs[-1] = (runs[-1][0], m)
        else:
            runs.append((m, m))
    return runs


def grid_for(dates, step_days=STEP_DAYS):
    """Global grid of step_days that ends exactly on the latest date."""
    end = dates.max()
    start = dates.min()
    n = int((end - start).days // step_days) + 1
    return pd.date_range(end=end, periods=n, freq=f"{step_days}D")


def resample(obs, grid, dry_months, max_gap_days=MAX_GAP_DAYS):
    """obs: Series indexed by date. Interpolate onto grid points inside a dry season only
    where the surrounding observations are at most max_gap_days apart."""
    out = pd.Series(np.nan, index=grid)
    if obs.empty:
        return out
    seasons = obs.groupby(obs.index.map(lambda d: season_of(d, dry_months)))
    for _, s in seasons:
        s = s.sort_index()
        g = grid[(grid >= s.index.min()) & (grid <= s.index.max())]
        if len(g) == 0:
            continue
        t_obs = s.index.values.astype("datetime64[D]").astype(np.int64)
        t_g = g.values.astype("datetime64[D]").astype(np.int64)
        vals = np.interp(t_g, t_obs, s.values)
        nxt = np.searchsorted(t_obs, t_g, side="left")
        prv = np.clip(nxt - 1, 0, len(t_obs) - 1)
        nxt = np.clip(nxt, 0, len(t_obs) - 1)
        exact = t_obs[nxt] == t_g
        gap = t_obs[nxt] - t_obs[prv]
        ok = exact | (gap <= max_gap_days)
        out.loc[g[ok]] = vals[ok]
    return out


def wide_series(cov, stretch_ids, grid, dry_months, max_gap_days=MAX_GAP_DAYS):
    """One resampled column per stretch id; cov has date, stretch_id and pct."""
    cols = {}
    for sid in stretch_ids:
        obs = cov[cov["stretch_id"] == sid].set_index("date")["pct"]
        cols[sid] = resample(obs, grid, dry_months, max_gap_days)
    return pd.DataFrame(cols, index=grid)
