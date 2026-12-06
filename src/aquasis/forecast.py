"""Feature table and action-line logic for the two-week coverage forecast. No I/O.

Target: observed coverage 10-15 days after a grid date, the pass nearest 14 days.
Features: current pct, pct 5 and 10 days earlier, upstream-neighbour pct, 14-day mean
temperature and day of year. XGBoost is imported only when a model is built.
"""

import numpy as np
import pandas as pd

HORIZON = (10, 15)
HORIZON_DAYS = 14
FEATURES = ["pct", "pct_lag5", "pct_lag10", "up_pct", "temp14", "doy"]
OUTPUT_COLUMNS = ["stretch_id", "base_date", "forecast_date", "pct_current", "pct_forecast",
                  "crosses_action_line"]


def rolling_temperature(temp, window=14, min_periods=7):
    """Daily temperature forward-filled, then a rolling mean (temp has date and temp)."""
    t = temp.set_index("date")["temp"].asfreq("D").ffill()
    return t.rolling(window, min_periods=min_periods).mean()


def nearest_target(obs, d, horizon=HORIZON, horizon_days=HORIZON_DAYS):
    """Observed value in [d + horizon[0], d + horizon[1]] nearest d + horizon_days, or NaN."""
    win = obs[(obs.index >= d + pd.Timedelta(days=horizon[0])) &
              (obs.index <= d + pd.Timedelta(days=horizon[1]))]
    if not len(win):
        return np.nan
    j = np.argmin(np.abs((win.index - (d + pd.Timedelta(days=horizon_days))).days))
    return win.iloc[j]


def feature_table(cov, stretches, wide, temp, horizon=HORIZON, horizon_days=HORIZON_DAYS):
    """One row per (stretch, grid date) with a current value; target NaN when unobserved."""
    temp14 = rolling_temperature(temp)
    order = dict(zip(stretches["stretch_id"], stretches["order"]))
    by_order = {v: k for k, v in order.items()}
    obs = {sid: g.set_index("date")["pct"].sort_index() for sid, g in cov.groupby("stretch_id")}

    rows = []
    for sid in stretches["stretch_id"]:
        s = wide[sid]
        up_id = by_order.get(order[sid] - 1)
        up = wide[up_id] if up_id else pd.Series(np.nan, index=wide.index)
        o = obs.get(sid, pd.Series(dtype=float))
        for i, d in enumerate(wide.index):
            cur = s.iloc[i]
            if np.isnan(cur):
                continue
            rows.append(dict(
                stretch_id=sid, base_date=d, pct=cur,
                pct_lag5=s.iloc[i - 1] if i >= 1 else np.nan,
                pct_lag10=s.iloc[i - 2] if i >= 2 else np.nan,
                up_pct=up.iloc[i],
                temp14=temp14.asof(d) if len(temp14) else np.nan,
                doy=d.day_of_year, target=nearest_target(o, d, horizon, horizon_days),
            ))
    return pd.DataFrame(rows)


def split_train_test(features, train_end):
    """Rows with a target, split by base date: train <= train_end < test."""
    labelled = features.dropna(subset=["target"])
    train = labelled[labelled["base_date"] <= train_end]
    test = labelled[labelled["base_date"] > train_end]
    return labelled, train, test


def build_model():
    from xgboost import XGBRegressor

    return XGBRegressor(n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.9,
                        colsample_bytree=0.9, random_state=7, n_jobs=2)


def clip_fraction(values):
    """Coverage predictions are fractions: clip to [0, 1]."""
    return np.clip(values, 0, 1)


def crosses_action_line(current, forecast, line):
    """Below the line now and at or above it at the forecast date."""
    return (current < line) & (forecast >= line)


def forecast_frame(latest, predictions, action_line, horizon_days=HORIZON_DAYS):
    """The forecast.csv rows for the latest grid date."""
    out = latest.copy()
    out["pct_forecast"] = clip_fraction(predictions).round(4)
    out["forecast_date"] = out["base_date"] + pd.Timedelta(days=horizon_days)
    out["crosses_action_line"] = crosses_action_line(out["pct"], out["pct_forecast"],
                                                     action_line)
    return out[["stretch_id", "base_date", "forecast_date", "pct", "pct_forecast",
                "crosses_action_line"]].rename(columns={"pct": "pct_current"})
