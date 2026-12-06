"""M6: source attribution (which upstream stretches lead the hotspot) and a 2-week forecast.

(a) Attribution: each stretch resampled to 5-day steps within each dry season
    (interpolating only across gaps of 15 days or less, never across seasons). Target =
    the region's hotspot (for Pune, Mundhwa = mean of MM-27 and MM-28). Pearson r for
    every upstream stretch at lags 0, 5, ..., 30 days; best lag, r and n saved to
    outputs/attribution.csv.
(b) Forecast: XGBoost regressor, target = observed coverage 10-15 days ahead (nearest to
    14 days). Features: current pct, pct 5 and 10 days earlier, upstream-neighbour pct,
    14-day mean temperature (Open-Meteo, cached), day of year. Train up to the region's
    train_end, test after it, MAE against persistence ("no change"). Refit on all data and
    forecast every stretch from the latest pass into outputs/forecast.csv.

The logic lives in src/aquasis/ (timeseries, attribution, forecast); this script only
reads, fetches temperature and writes.
"""

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import geopandas as gpd  # noqa: E402
import pandas as pd  # noqa: E402
import requests  # noqa: E402
from sklearn.metrics import mean_absolute_error  # noqa: E402

import config  # noqa: E402
from aquasis.attribution import rank_upstream  # noqa: E402
from aquasis.forecast import (FEATURES, build_model, clip_fraction,  # noqa: E402
                              feature_table, forecast_frame, split_train_test)
from aquasis.timeseries import grid_for, wide_series  # noqa: E402

REGION = config.REGION
TARGET_IDS = list(REGION.hotspot_ids)
TRAIN_END = pd.Timestamp(REGION.train_end)


def load():
    cov = pd.read_parquet(config.COVERAGE_PARQUET)
    cov["date"] = pd.to_datetime(cov["date"])
    st = gpd.read_file(config.STRETCHES_GEOJSON)[["stretch_id", "order", "place", "jurisdiction"]]
    return cov, st.sort_values("order").reset_index(drop=True)


def temperature(start, end):
    """Daily mean temperature at the region's weather point, cached to data/raw/temp.parquet."""
    path = config.TEMP_PARQUET
    if path.exists():
        t = pd.read_parquet(path)
        if t["date"].min() <= start and t["date"].max() >= end - pd.Timedelta(days=10):
            return t
    lat, lon = REGION.weather_point
    resp = requests.get(
        "https://archive-api.open-meteo.com/v1/archive",
        params={"latitude": lat, "longitude": lon,
                "start_date": (start - pd.Timedelta(days=30)).strftime("%Y-%m-%d"),
                "end_date": end.strftime("%Y-%m-%d"),
                "daily": "temperature_2m_mean", "timezone": REGION.timezone},
        timeout=60,
    )
    resp.raise_for_status()
    d = resp.json()["daily"]
    t = pd.DataFrame({"date": pd.to_datetime(d["time"]), "temp": d["temperature_2m_mean"]})
    t = t.dropna()
    path.parent.mkdir(parents=True, exist_ok=True)
    t.to_parquet(path, index=False)
    return t


def write_metrics(payload):
    out = {}
    if config.MODEL_METRICS_JSON.exists():
        out = json.loads(config.MODEL_METRICS_JSON.read_text(encoding="utf-8"))
    out.update(payload)
    config.MODEL_METRICS_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")


def main():
    cov, st = load()
    grid = grid_for(cov["date"])
    wide = wide_series(cov, st["stretch_id"], grid, REGION.dry_months)

    att = rank_upstream(wide, st, TARGET_IDS)
    att.to_csv(config.ATTRIBUTION_CSV, index=False)
    print(f"Upstream stretches that lead {REGION.hotspot_name} ({REGION.hotspot_label}), top 5:")
    for r in att.head(5).itertuples():
        print(f"  {r.stretch_id} {r.place} ({r.jurisdiction}) leads by about "
              f"{r.best_lag_days} days, r = {r.r:.2f}, n = {r.n}")

    temp = temperature(cov["date"].min(), cov["date"].max())
    ft = feature_table(cov, st, wide, temp)
    labelled, train, test = split_train_test(ft, TRAIN_END)

    xgb = build_model().fit(train[FEATURES], train["target"])
    pred = clip_fraction(xgb.predict(test[FEATURES]))
    mae_xgb = mean_absolute_error(test["target"], pred)
    mae_persist = mean_absolute_error(test["target"], test["pct"])
    beats = mae_xgb < mae_persist
    print(f"\nForecast (10-15 days ahead), test {REGION.test_label}: n = {len(test)}")
    print(f"  XGBoost MAE:     {mae_xgb * 100:.1f} pts")
    print(f"  Persistence MAE: {mae_persist * 100:.1f} pts")
    print("  XGBoost beats persistence." if beats else
          "  XGBoost does NOT beat persistence; present the forecast as exploratory.")

    # Refit on everything and forecast from the latest pass
    final = build_model().fit(labelled[FEATURES], labelled["target"])
    latest = ft[ft["base_date"] == grid[-1]]
    out = forecast_frame(latest, final.predict(latest[FEATURES]), config.ACTION_LINE)
    out.to_csv(config.FORECAST_CSV, index=False)
    print(f"\nForecast from {grid[-1]:%d %b %Y}: {len(out)} stretches, "
          f"{int(out['crosses_action_line'].sum())} forecast to cross "
          f"{config.ACTION_LINE:.0%} -> {config.FORECAST_CSV.relative_to(config.ROOT)}")

    write_metrics({"forecast": {
        "model": "XGBoost regressor (300 trees, depth 3)",
        "target": "observed coverage 10-15 days ahead, nearest to 14 days",
        "features": FEATURES,
        "train": f"base dates up to {TRAIN_END:%Y-%m-%d} (n = {len(train)})",
        "test": f"base dates {REGION.test_label} (n = {len(test)})",
        "mae_xgb_pts": round(mae_xgb * 100, 2),
        "mae_persistence_pts": round(mae_persist * 100, 2),
        "beats_persistence": bool(beats),
        "attribution_target": f"{REGION.hotspot_name} = mean of {REGION.hotspot_label}",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }})


if __name__ == "__main__":
    main()
