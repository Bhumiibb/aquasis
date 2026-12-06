"""M6: source attribution (which upstream stretches lead Mundhwa) and a 2-week forecast.

(a) Attribution: each stretch resampled to 5-day steps within each dry season
    (interpolating only across gaps of 15 days or less, never across seasons). Target =
    Mundhwa = mean of MM-27 and MM-28. Pearson r for every upstream stretch at lags
    0, 5, ..., 30 days; best lag, r and n saved to outputs/attribution.csv.
(b) Forecast: XGBoost regressor, target = observed coverage 10-15 days ahead (nearest to
    14 days). Features: current pct, pct 5 and 10 days earlier, upstream-neighbour pct,
    14-day mean temperature (Open-Meteo, cached), day of year. Train <= 2024-12-31, test
    2025-26, MAE against persistence ("no change"). Refit on all data and forecast every
    stretch from the latest pass into outputs/forecast.csv.
"""

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import requests  # noqa: E402
from sklearn.metrics import mean_absolute_error  # noqa: E402
from xgboost import XGBRegressor  # noqa: E402

import config  # noqa: E402

STEP_DAYS = 5
MAX_GAP_DAYS = 15
LAGS = list(range(0, 31, STEP_DAYS))
TARGET_IDS = ["MM-27", "MM-28"]  # Mundhwa (confirmed: mean of the two)
HORIZON = (10, 15)
HORIZON_DAYS = 14
TRAIN_END = pd.Timestamp("2024-12-31")
FEATURES = ["pct", "pct_lag5", "pct_lag10", "up_pct", "temp14", "doy"]
PUNE = (18.52, 73.86)


def season_of(d):
    """Dry season Oct Y to May Y+1 is labelled Y+1."""
    return d.year + 1 if d.month >= 10 else d.year


def load():
    cov = pd.read_parquet(config.COVERAGE_PARQUET)
    cov["date"] = pd.to_datetime(cov["date"])
    st = gpd.read_file(config.STRETCHES_GEOJSON)[["stretch_id", "order", "place", "jurisdiction"]]
    return cov, st.sort_values("order").reset_index(drop=True)


def grid_for(cov):
    """Global 5-day grid that ends exactly on the latest pass."""
    end = cov["date"].max()
    start = cov["date"].min()
    n = int((end - start).days // STEP_DAYS) + 1
    return pd.date_range(end=end, periods=n, freq=f"{STEP_DAYS}D")


def resample(obs, grid):
    """obs: Series indexed by date. Interpolate onto grid points inside a dry season only
    where the surrounding observations are at most MAX_GAP_DAYS apart."""
    out = pd.Series(np.nan, index=grid)
    if obs.empty:
        return out
    seasons = obs.groupby(obs.index.map(season_of))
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
        ok = exact | (gap <= MAX_GAP_DAYS)
        out.loc[g[ok]] = vals[ok]
    return out


def wide_series(cov, st, grid):
    cols = {}
    for sid in st["stretch_id"]:
        obs = cov[cov["stretch_id"] == sid].set_index("date")["pct"]
        cols[sid] = resample(obs, grid)
    return pd.DataFrame(cols, index=grid)


def attribution(wide, st):
    target = wide[TARGET_IDS].mean(axis=1, skipna=False)
    first_target_order = st.loc[st["stretch_id"].isin(TARGET_IDS), "order"].min()
    rows = []
    for _, s in st[st["order"] < first_target_order].iterrows():
        up = wide[s["stretch_id"]]
        best = None
        for lag in LAGS:
            k = lag // STEP_DAYS
            pair = pd.DataFrame({"up": up, "t": target.shift(-k)}).dropna()
            if len(pair) < 10 or pair["up"].std() == 0 or pair["t"].std() == 0:
                continue
            r = pair["up"].corr(pair["t"])
            if best is None or r > best[1]:
                best = (lag, r, len(pair))
        if best:
            rows.append(dict(stretch_id=s["stretch_id"], place=s["place"],
                             jurisdiction=s["jurisdiction"], best_lag_days=best[0],
                             r=round(best[1], 3), n=best[2]))
    att = pd.DataFrame(rows).sort_values("r", ascending=False).reset_index(drop=True)
    att.to_csv(config.ATTRIBUTION_CSV, index=False)
    return att


def temperature(start, end):
    """Daily mean temperature for Pune, cached to data/raw/temp.parquet."""
    path = config.TEMP_PARQUET
    if path.exists():
        t = pd.read_parquet(path)
        if t["date"].min() <= start and t["date"].max() >= end - pd.Timedelta(days=10):
            return t
    resp = requests.get(
        "https://archive-api.open-meteo.com/v1/archive",
        params={"latitude": PUNE[0], "longitude": PUNE[1],
                "start_date": (start - pd.Timedelta(days=30)).strftime("%Y-%m-%d"),
                "end_date": end.strftime("%Y-%m-%d"),
                "daily": "temperature_2m_mean", "timezone": "Asia/Kolkata"},
        timeout=60,
    )
    resp.raise_for_status()
    d = resp.json()["daily"]
    t = pd.DataFrame({"date": pd.to_datetime(d["time"]), "temp": d["temperature_2m_mean"]})
    t = t.dropna()
    path.parent.mkdir(parents=True, exist_ok=True)
    t.to_parquet(path, index=False)
    return t


def feature_table(cov, st, wide, temp):
    t = temp.set_index("date")["temp"].asfreq("D").ffill()
    temp14 = t.rolling(14, min_periods=7).mean()
    order = dict(zip(st["stretch_id"], st["order"]))
    by_order = {v: k for k, v in order.items()}
    obs = {sid: g.set_index("date")["pct"].sort_index() for sid, g in cov.groupby("stretch_id")}

    rows = []
    for sid in st["stretch_id"]:
        s = wide[sid]
        up_id = by_order.get(order[sid] - 1)
        up = wide[up_id] if up_id else pd.Series(np.nan, index=wide.index)
        o = obs.get(sid, pd.Series(dtype=float))
        for i, d in enumerate(wide.index):
            cur = s.iloc[i]
            if np.isnan(cur):
                continue
            win = o[(o.index >= d + pd.Timedelta(days=HORIZON[0])) &
                    (o.index <= d + pd.Timedelta(days=HORIZON[1]))]
            target = np.nan
            if len(win):
                j = np.argmin(np.abs((win.index - (d + pd.Timedelta(days=HORIZON_DAYS))).days))
                target = win.iloc[j]
            rows.append(dict(
                stretch_id=sid, base_date=d, pct=cur,
                pct_lag5=s.iloc[i - 1] if i >= 1 else np.nan,
                pct_lag10=s.iloc[i - 2] if i >= 2 else np.nan,
                up_pct=up.iloc[i],
                temp14=temp14.asof(d) if len(temp14) else np.nan,
                doy=d.day_of_year, target=target,
            ))
    return pd.DataFrame(rows)


def model():
    return XGBRegressor(n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.9,
                        colsample_bytree=0.9, random_state=7, n_jobs=2)


def write_metrics(payload):
    out = {}
    if config.MODEL_METRICS_JSON.exists():
        out = json.loads(config.MODEL_METRICS_JSON.read_text(encoding="utf-8"))
    out.update(payload)
    config.MODEL_METRICS_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")


def main():
    cov, st = load()
    grid = grid_for(cov)
    wide = wide_series(cov, st, grid)

    att = attribution(wide, st)
    print("Upstream stretches that lead Mundhwa (MM-27/28), top 5:")
    for r in att.head(5).itertuples():
        print(f"  {r.stretch_id} {r.place} ({r.jurisdiction}) leads by about "
              f"{r.best_lag_days} days, r = {r.r:.2f}, n = {r.n}")

    temp = temperature(cov["date"].min(), cov["date"].max())
    ft = feature_table(cov, st, wide, temp)
    labelled = ft.dropna(subset=["target"])
    train = labelled[labelled["base_date"] <= TRAIN_END]
    test = labelled[labelled["base_date"] > TRAIN_END]

    xgb = model().fit(train[FEATURES], train["target"])
    pred = np.clip(xgb.predict(test[FEATURES]), 0, 1)
    mae_xgb = mean_absolute_error(test["target"], pred)
    mae_persist = mean_absolute_error(test["target"], test["pct"])
    beats = mae_xgb < mae_persist
    print(f"\nForecast (10-15 days ahead), test 2025-26: n = {len(test)}")
    print(f"  XGBoost MAE:     {mae_xgb * 100:.1f} pts")
    print(f"  Persistence MAE: {mae_persist * 100:.1f} pts")
    print("  XGBoost beats persistence." if beats else
          "  XGBoost does NOT beat persistence; present the forecast as exploratory.")

    # Refit on everything and forecast from the latest pass
    final = model().fit(labelled[FEATURES], labelled["target"])
    latest = ft[ft["base_date"] == grid[-1]].copy()
    latest["pct_forecast"] = np.clip(final.predict(latest[FEATURES]), 0, 1).round(4)
    latest["forecast_date"] = latest["base_date"] + pd.Timedelta(days=HORIZON_DAYS)
    latest["crosses_action_line"] = (latest["pct"] < config.ACTION_LINE) & (
        latest["pct_forecast"] >= config.ACTION_LINE)
    out = latest[["stretch_id", "base_date", "forecast_date", "pct", "pct_forecast",
                  "crosses_action_line"]].rename(columns={"pct": "pct_current"})
    out.to_csv(config.FORECAST_CSV, index=False)
    print(f"\nForecast from {grid[-1]:%d %b %Y}: {len(out)} stretches, "
          f"{int(out['crosses_action_line'].sum())} forecast to cross "
          f"{config.ACTION_LINE:.0%} -> {config.FORECAST_CSV.relative_to(config.ROOT)}")

    write_metrics({"forecast": {
        "model": "XGBoost regressor (300 trees, depth 3)",
        "target": "observed coverage 10-15 days ahead, nearest to 14 days",
        "features": FEATURES,
        "train": f"base dates up to {TRAIN_END:%Y-%m-%d} (n = {len(train)})",
        "test": f"base dates 2025-26 (n = {len(test)})",
        "mae_xgb_pts": round(mae_xgb * 100, 2),
        "mae_persistence_pts": round(mae_persist * 100, 2),
        "beats_persistence": bool(beats),
        "attribution_target": "Mundhwa = mean of MM-27 and MM-28",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }})


if __name__ == "__main__":
    main()
