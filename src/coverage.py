"""M4: floating-vegetation coverage per stretch for every clear dry-season pass, 2019-2026.

For each Oct-May Sentinel-2 day over BBOX with < 20% cloud: Cloud Score+ mask
(cs_cdf >= 0.6), classify the channel (trained RF, or the NDVI rule if
model_metrics.json says so), and reduceRegions at 10 m per stretch. One small getInfo
per pass (a whole-year map hits Earth Engine's concurrency limit with the RF), newest
year first.

Outputs
  data/processed/coverage_<year>.parquet   one file per finished year
  data/processed/coverage.parquet          all finished years, valid_pixel_frac >= 0.6
  outputs/coverage.log                     progress (when run with nohup as in CLAUDE.md)
Columns: date, stretch_id, pct (0-1), valid_pixel_frac, floating_m2
"""

import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ee  # noqa: E402
import pandas as pd  # noqa: E402

import config  # noqa: E402
from classifier import CLASSES, NDVI_RULE, add_indices, build_rf  # noqa: E402

UTM = "EPSG:32643"
CS_MIN = 0.6
MIN_VALID = 0.6
COLUMNS = ["date", "stretch_id", "pct", "valid_pixel_frac", "floating_m2"]
HYACINTH = CLASSES.index("hyacinth")


def log(msg):
    print(f"{datetime.now():%H:%M:%S}  {msg}", flush=True)


def load_stretches():
    data = json.loads(config.STRETCHES_GEOJSON.read_text(encoding="utf-8"))
    feats = [
        ee.Feature(ee.Geometry(f["geometry"]), {"stretch_id": f["properties"]["stretch_id"]})
        for f in data["features"]
        if f["geometry"]
    ]
    return ee.FeatureCollection(feats)


def classifier_fn():
    metrics = {}
    if config.MODEL_METRICS_JSON.exists():
        metrics = json.loads(config.MODEL_METRICS_JSON.read_text(encoding="utf-8"))
    if metrics.get("classifier_used") == "rf":
        rf = build_rf()
        log("Classifier: Random Forest (from data/processed/rf_training.csv)")
        return lambda img: add_indices(img).classify(rf).eq(HYACINTH)
    log(f"Classifier: NDVI > {NDVI_RULE} rule")
    return lambda img: img.normalizedDifference(["B8", "B4"]).gt(NDVI_RULE)


def dry_season_days(region, start, end):
    cs = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")
    months = ee.Filter.Or(
        ee.Filter.calendarRange(1, 5, "month"), ee.Filter.calendarRange(10, 12, "month")
    )
    return (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(region)
        .filterDate(start, end)
        .filter(months)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", config.CLOUD_MAX))
        .linkCollection(cs, ["cs_cdf"])
    )


def with_retry(fn, tries=6):
    """Earth Engine answers 429 'Too many concurrent aggregations' under load: back off."""
    for attempt in range(1, tries + 1):
        try:
            return fn()
        except Exception as exc:  # EEException or HttpError 429
            if attempt == tries or "concurrent" not in str(exc).lower() and "429" not in str(exc):
                raise
            time.sleep(5 * attempt)


def coverage_rows(stretches, classify, start, end):
    """Per (day, stretch) floating, valid and total pixel sums, one small getInfo per pass.

    A single server-side map over a whole year (one getInfo per year) hits Earth
    Engine's 'Too many concurrent aggregations' limit with the RF, so passes go one by one.
    """
    region = stretches.geometry().bounds()
    col = dry_season_days(region, start, end)
    days = sorted({
        datetime.utcfromtimestamp(t / 1000).strftime("%Y-%m-%d")
        for t in with_retry(lambda: col.aggregate_array("system:time_start").getInfo())
    })

    def per_day(day):
        d0 = ee.Date(day)
        tiles = col.filterDate(d0, d0.advance(1, "day"))
        img = tiles.mosaic()
        clear = img.select("cs_cdf").gte(CS_MIN)
        floating = classify(img).updateMask(clear).rename("floating")
        valid = ee.Image.constant(1).updateMask(clear).rename("valid")
        total = ee.Image.constant(1).rename("total")
        stack = total.addBands(valid).addBands(floating)
        sums = stack.reduceRegions(
            collection=stretches, reducer=ee.Reducer.sum(), scale=10, crs=UTM
        )
        return sums.map(
            lambda f: ee.Feature(None, {
                "date": day,
                "stretch_id": f.get("stretch_id"),
                "total": f.get("total"),
                "valid": f.get("valid"),
                "floating": f.get("floating"),
            })
        )

    rows = []
    for i, day in enumerate(days, start=1):
        feats = with_retry(lambda: per_day(day).getInfo()["features"])
        rows += [f["properties"] for f in feats]
        if i % 10 == 0:
            log(f"  {start[:4]}: {i}/{len(days)} passes")
    return rows


def to_frame(rows):
    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=COLUMNS)
    for c in ("total", "valid", "floating"):
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    df["valid_pixel_frac"] = (df["valid"] / df["total"].where(df["total"] > 0)).fillna(0.0)
    df["pct"] = (df["floating"] / df["valid"].where(df["valid"] > 0)).fillna(0.0)
    df["floating_m2"] = df["floating"] * 100.0  # 10 m pixels
    df["date"] = pd.to_datetime(df["date"])
    return df[COLUMNS].sort_values(["date", "stretch_id"]).reset_index(drop=True)


def run_year(stretches, classify, year):
    return coverage_rows(stretches, classify, f"{year}-01-01", f"{year + 1}-01-01")


def combine():
    parts = [pd.read_parquet(p) for p in sorted(config.DATA_PROCESSED.glob("coverage_[0-9]*.parquet"))]
    if not parts:
        return None
    df = pd.concat(parts, ignore_index=True)
    kept = df[df["valid_pixel_frac"] >= MIN_VALID].sort_values(["date", "stretch_id"])
    kept.reset_index(drop=True).to_parquet(config.COVERAGE_PARQUET, index=False)
    return kept


def main():
    ee.Initialize(project=config.EE_PROJECT)
    stretches = load_stretches()
    classify = classifier_fn()
    years = sorted(config.YEARS, reverse=True)
    log(f"Years, newest first: {years}")
    for year in years:
        out = config.DATA_PROCESSED / f"coverage_{year}.parquet"
        if out.exists():
            log(f"{year}: cached, skipping")
            continue
        t0 = time.time()
        df = to_frame(run_year(stretches, classify, year))
        df.to_parquet(out, index=False)
        usable = df[df["valid_pixel_frac"] >= MIN_VALID]
        log(f"{year}: {df['date'].nunique()} passes, {len(usable)} usable stretch rows, "
            f"{time.time() - t0:.0f} s -> {out.name}")
        combine()
    kept = combine()
    log(f"Done: {0 if kept is None else len(kept)} rows in coverage.parquet")


if __name__ == "__main__":
    main()
