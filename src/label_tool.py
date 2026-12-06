"""M3 step 1: label sheets for hand labelling (no interactive drawing).

Picks one clear Sentinel-2 date with heavy mats and one clean date (windows from the region
profile; for Pune May 2025 and Nov-Dec),
samples 90 channel pixels (about a third high-NDVI), and writes:
  outputs/label_sheet_<date>.png       numbered 200 x 200 m true-colour chips
  data/processed/labels_template.csv   point_id, date, lon, lat, label (label empty)
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ee  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import config  # noqa: E402

UTM = config.UTM
SCALE = 10
CS_MIN = 0.6  # Cloud Score+ cs_cdf threshold
CHIP_PX = 20  # 200 m at 10 m
PER_DATE = 45
HIGH_PER_DATE = 15  # about a third high-NDVI
NDVI_HIGH = 0.3
# Date windows from the region profile [labelling]; Pune: May 2025 (mats), Nov-Dec (clean)
WINDOWS = config.REGION.labelling


def channel_geometry():
    data = json.loads(config.STRETCHES_GEOJSON.read_text(encoding="utf-8"))
    polys = [f["geometry"] for f in data["features"] if f["geometry"]]
    return ee.Geometry.MultiPolygon(
        [ring for g in polys for ring in
         (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]])]
    )


def s2_collection(region, start, end):
    cs = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")
    return (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(region)
        .filterDate(start, end)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", config.CLOUD_MAX))
        .linkCollection(cs, ["cs_cdf"])
    )


def masked_day(region, day):
    """Cloud Score+ masked mosaic of every tile on one day."""
    start = ee.Date(day)
    col = s2_collection(region, start, start.advance(1, "day"))
    return col.map(lambda im: im.updateMask(im.select("cs_cdf").gte(CS_MIN))).mosaic()


def pick_day(region, kind):
    """Clearest day in the first window that has a scene: highest clear fraction over the channel."""
    for start, end in WINDOWS[kind]:
        col = s2_collection(region, start, end)
        days = col.aggregate_array("system:time_start").getInfo()
        if not days:
            continue
        best, best_frac = None, -1.0
        for day in sorted({pd.to_datetime(t, unit="ms").strftime("%Y-%m-%d") for t in days}):
            img = masked_day(region, day)
            frac = (
                img.select("B4").mask().reduceRegion(ee.Reducer.mean(), region, 20, maxPixels=1e9)
                .get("B4").getInfo()
            ) or 0.0
            if frac > best_frac:
                best, best_frac = day, frac
        if best:
            return best, best_frac
    raise RuntimeError(f"No clear {kind} scene found in {WINDOWS[kind]}")


def sample_points(region, img, day, seed):
    ndvi = img.normalizedDifference(["B8", "B4"]).rename("NDVI")
    strat = ndvi.gt(NDVI_HIGH).rename("high").toInt()
    fc = ndvi.addBands(strat).stratifiedSample(
        numPoints=PER_DATE,
        classBand="high",
        region=region,
        scale=SCALE,
        projection=UTM,
        classValues=[0, 1],
        classPoints=[PER_DATE - HIGH_PER_DATE, HIGH_PER_DATE],
        seed=seed,
        geometries=True,
    )
    feats = fc.getInfo()["features"]
    rows = []
    for f in feats:
        lon, lat = f["geometry"]["coordinates"]
        rows.append(dict(date=day, lon=lon, lat=lat, ndvi=f["properties"]["NDVI"]))
    return rows


def rgb_array(img, bounds_utm):
    """True-colour uint8 array for the channel's bounding box, plus its grid origin."""
    x0, y0, x1, y1 = bounds_utm
    x0, y0, x1, y1 = x0 - 200, y0 - 200, x1 + 200, y1 + 200
    w, h = int((x1 - x0) / SCALE), int((y1 - y0) / SCALE)
    vis = img.visualize(bands=["B4", "B3", "B2"], min=0, max=2500, gamma=1.3)
    arr = ee.data.computePixels(
        {
            "expression": vis,
            "fileFormat": "NUMPY_NDARRAY",
            "grid": {
                "dimensions": {"width": w, "height": h},
                "affineTransform": {
                    "scaleX": SCALE, "shearX": 0, "translateX": x0,
                    "shearY": 0, "scaleY": -SCALE, "translateY": y1,
                },
                "crsCode": UTM,
            },
        }
    )
    rgb = np.dstack([arr["vis-red"], arr["vis-green"], arr["vis-blue"]]).astype(np.uint8)
    return rgb, x0, y1


def render_sheet(rows, rgb, x0, y1, day, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from pyproj import Transformer

    sys.path.insert(0, str(config.ROOT))
    from ui import theme

    family = "sans-serif"
    font = config.FONTS / "AnekLatin-Variable.ttf"
    if font.exists():
        font_manager.fontManager.addfont(str(font))
        family = font_manager.FontProperties(fname=str(font)).get_name()

    to_utm = Transformer.from_crs("EPSG:4326", UTM, always_xy=True)
    cols = 9
    nrows = int(np.ceil(len(rows) / cols))
    fig, axes = plt.subplots(nrows, cols, figsize=(cols * 2.0, nrows * 2.2), dpi=110)
    fig.patch.set_facecolor(theme.GROUND)
    half = CHIP_PX // 2
    for ax in axes.flat:
        ax.set_axis_off()
    for ax, r in zip(axes.flat, rows):
        x, y = to_utm.transform(r["lon"], r["lat"])
        col, row = int((x - x0) / SCALE), int((y1 - y) / SCALE)
        chip = rgb[max(row - half, 0): row + half, max(col - half, 0): col + half]
        ax.imshow(chip, interpolation="nearest", extent=(0, chip.shape[1], chip.shape[0], 0))
        cx, cy = col - max(col - half, 0) + 0.5, row - max(row - half, 0) + 0.5
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):  # small crosshair, open centre
            ax.plot([cx + dx * 0.9, cx + dx * 2.6], [cy + dy * 0.9, cy + dy * 2.6],
                    color=theme.INK, linewidth=1.4, solid_capstyle="butt")
        ax.set_title(str(r["point_id"]), fontsize=11, color=theme.INK, family=family, pad=3)
    fig.suptitle(
        f"Sentinel-2 true colour, {day}. Each chip is 200 x 200 m; label the pixel inside "
        "the crosshair as water, hyacinth or other.",
        x=0.01, ha="left", fontsize=11, color=theme.INK_2, family=family,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path, facecolor=theme.GROUND)
    plt.close(fig)


def main():
    # Never overwrite hand labels: the template is rewritten with empty labels below.
    if config.LABELS_CSV.exists() and "--force" not in sys.argv:
        done = pd.read_csv(config.LABELS_CSV)["label"].fillna("").astype(str).str.strip()
        if (done != "").any():
            print(f"{config.LABELS_CSV.relative_to(config.ROOT)} already has {(done != '').sum()} "
                  "labels; not overwriting. Pass --force to start a new label sheet.")
            return
    ee.Initialize(project=config.EE_PROJECT)
    region = channel_geometry()
    import geopandas as gpd

    bounds = gpd.read_file(config.STRETCHES_GEOJSON).to_crs(UTM).total_bounds

    all_rows = []
    for seed, kind in enumerate(("mats", "clean"), start=1):
        day, frac = pick_day(region, kind)
        print(f"{kind}: {day} ({frac:.0%} of the channel clear after Cloud Score+)")
        img = masked_day(region, day)
        rows = sample_points(region, img, day, seed)
        start_id = len(all_rows) + 1
        for i, r in enumerate(rows):
            r["point_id"] = start_id + i
        rgb, x0, y1 = rgb_array(img, bounds)
        path = config.OUTPUTS / f"label_sheet_{day}.png"
        render_sheet(rows, rgb, x0, y1, day, path)
        high = sum(r["ndvi"] > NDVI_HIGH for r in rows)
        print(f"  {len(rows)} points ({high} high-NDVI) -> {path.relative_to(config.ROOT)}")
        all_rows.extend(rows)

    df = pd.DataFrame(all_rows)[["point_id", "date", "lon", "lat"]]
    df["label"] = ""
    df.to_csv(config.LABELS_CSV, index=False)
    print(f"{len(df)} points -> {config.LABELS_CSV.relative_to(config.ROOT)}")


if __name__ == "__main__":
    main()
