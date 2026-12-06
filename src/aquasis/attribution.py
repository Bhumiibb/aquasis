"""Which upstream stretches move with (or lead) the hotspot. No I/O.

For every stretch upstream of the hotspot, Pearson r between its resampled coverage and
the hotspot's (mean of the hotspot stretches) at each lag; the best lag is kept.
Association, not proof.
"""

import pandas as pd

from aquasis.timeseries import STEP_DAYS

LAGS = list(range(0, 31, STEP_DAYS))
MIN_PAIRS = 10
COLUMNS = ["stretch_id", "place", "jurisdiction", "best_lag_days", "r", "n"]


def hotspot_series(wide, target_ids):
    """Mean coverage of the hotspot stretches; missing when any of them is missing."""
    return wide[list(target_ids)].mean(axis=1, skipna=False)


def best_lag(up, target, lags=LAGS, step_days=STEP_DAYS, min_pairs=MIN_PAIRS):
    """(lag_days, r, n) with the highest r, or None when no lag has enough pairs.

    A lag of k days pairs upstream coverage today with hotspot coverage k days later.
    """
    best = None
    for lag in lags:
        k = lag // step_days
        pair = pd.DataFrame({"up": up, "t": target.shift(-k)}).dropna()
        # A flat series has no correlation. nunique, not std() == 0: the std of a constant
        # float series can come out as 1e-17 instead of 0.
        if len(pair) < min_pairs or pair["up"].nunique() < 2 or pair["t"].nunique() < 2:
            continue
        r = pair["up"].corr(pair["t"])
        if best is None or r > best[1]:
            best = (lag, r, len(pair))
    return best


def rank_upstream(wide, stretches, target_ids, lags=LAGS, step_days=STEP_DAYS):
    """Rank upstream stretches by r. stretches has stretch_id, order, place, jurisdiction."""
    target = hotspot_series(wide, target_ids)
    first_target_order = stretches.loc[stretches["stretch_id"].isin(target_ids), "order"].min()
    rows = []
    for _, s in stretches[stretches["order"] < first_target_order].iterrows():
        best = best_lag(wide[s["stretch_id"]], target, lags, step_days)
        if best:
            rows.append(dict(stretch_id=s["stretch_id"], place=s["place"],
                             jurisdiction=s["jurisdiction"], best_lag_days=best[0],
                             r=round(best[1], 3), n=best[2]))
    if not rows:
        return pd.DataFrame(columns=COLUMNS)
    return pd.DataFrame(rows).sort_values("r", ascending=False).reset_index(drop=True)


def all_same_pass(att):
    """True when every ranked stretch peaks on the same pass as the hotspot (lag 0)."""
    return bool(len(att)) and bool((att["best_lag_days"] == 0).all())
