"""M3 step 2: Random Forest on hand labels, with the NDVI > 0.3 rule as an honest baseline.

Reads data/processed/labels_template.csv (label = water / hyacinth / other), samples
B2, B3, B4, B8, B11, NDVI and MNDWI at each point on its own date, trains
ee.Classifier.smileRandomForest(100) on a 70/30 stratified split, and writes
outputs/model_metrics.json plus data/processed/rf_training.csv (so coverage.py can
rebuild the same classifier server-side).
"""

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ee  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402

import config  # noqa: E402
from label_tool import masked_day  # noqa: E402

CLASSES = ["water", "hyacinth", "other"]
BANDS = ["B2", "B3", "B4", "B8", "B11", "NDVI", "MNDWI"]
NDVI_RULE = 0.3
MIN_LABELS = 20
TRAINING_CSV = config.DATA_PROCESSED / "rf_training.csv"


def add_indices(img):
    ndvi = img.normalizedDifference(["B8", "B4"]).rename("NDVI")
    mndwi = img.normalizedDifference(["B3", "B11"]).rename("MNDWI")
    return img.select(["B2", "B3", "B4", "B8", "B11"]).addBands([ndvi, mndwi])


def ndvi_rule(image, channel):
    """Fallback classifier: inside the channel AND NDVI > 0.3 = floating vegetation (1)."""
    ndvi = image.normalizedDifference(["B8", "B4"])
    return ndvi.gt(NDVI_RULE).clip(channel).rename("floating")


def build_rf(training_csv=TRAINING_CSV):
    """Rebuild the trained RF server-side from the saved training rows."""
    df = pd.read_csv(training_csv)
    feats = [ee.Feature(None, {**{b: float(r[b]) for b in BANDS}, "class": int(r["class"])})
             for _, r in df.iterrows()]
    return ee.Classifier.smileRandomForest(100, seed=7).train(
        ee.FeatureCollection(feats), "class", BANDS
    )


def sample_bands(labels):
    """Band values at each labelled point, sampled on that point's own date."""
    region = ee.Geometry.Rectangle(list(config.BBOX))
    rows = []
    for day, grp in labels.groupby("date"):
        img = add_indices(masked_day(region, day))
        fc = ee.FeatureCollection(
            [ee.Feature(ee.Geometry.Point([r.lon, r.lat]), {"point_id": int(r.point_id)})
             for r in grp.itertuples()]
        )
        got = img.sampleRegions(collection=fc, scale=10, geometries=False).getInfo()
        for f in got["features"]:
            rows.append(f["properties"])
    vals = pd.DataFrame(rows)
    return labels.merge(vals, on="point_id", how="inner").dropna(subset=BANDS)


def metrics(y_true, y_pred, labels):
    return {
        "accuracy": round(accuracy_score(y_true, y_pred), 3),
        "f1": {
            c: round(f, 3)
            for c, f in zip(labels, f1_score(y_true, y_pred, labels=labels, average=None,
                                             zero_division=0))
        },
        "confusion_matrix": {
            "labels": labels,
            "rows_true_cols_pred": confusion_matrix(y_true, y_pred, labels=labels).tolist(),
        },
    }


def write_metrics(payload):
    out = {}
    if config.MODEL_METRICS_JSON.exists():
        out = json.loads(config.MODEL_METRICS_JSON.read_text(encoding="utf-8"))
    out.update(payload)
    config.MODEL_METRICS_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")


def main():
    labels = pd.read_csv(config.LABELS_CSV)
    labels["label"] = labels["label"].fillna("").astype(str).str.strip().str.lower()
    labels = labels[labels["label"].isin(CLASSES)].copy()
    # Excel may rewrite 2025-05-03 as 03-05-2025; read either, day first.
    labels["date"] = pd.to_datetime(labels["date"], format="mixed", dayfirst=True)
    labels["date"] = labels["date"].dt.strftime("%Y-%m-%d")
    print(f"Labelled points: {len(labels)} "
          f"({', '.join(f'{c} {int((labels.label == c).sum())}' for c in CLASSES)})")

    if len(labels) < MIN_LABELS or labels["label"].nunique() < 2:
        write_metrics({
            "rf": None,
            "classifier_used": "ndvi_rule",
            "note": f"Fewer than {MIN_LABELS} usable labels; using the NDVI > {NDVI_RULE} rule.",
            "generated_at": datetime.now().isoformat(timespec="seconds"),
        })
        print("Not enough labels: classifier_used = ndvi_rule (recorded in model_metrics.json)")
        return

    ee.Initialize(project=config.EE_PROJECT)
    data = sample_bands(labels)
    data["class"] = data["label"].map(CLASSES.index)
    try:
        train, test = train_test_split(data, test_size=0.3, stratify=data["label"],
                                       random_state=7)
    except ValueError:  # a class with a single label cannot be stratified
        train, test = train_test_split(data, test_size=0.3, random_state=7)
    train[["point_id", "date", "label", "class", *BANDS]].to_csv(TRAINING_CSV, index=False)

    rf = build_rf(TRAINING_CSV)
    test_fc = ee.FeatureCollection(
        [ee.Feature(None, {**{b: float(r[b]) for b in BANDS}, "point_id": int(r["point_id"])})
         for _, r in test.iterrows()]
    )
    pred = test_fc.classify(rf, "pred").getInfo()["features"]
    pred_map = {f["properties"]["point_id"]: CLASSES[int(f["properties"]["pred"])] for f in pred}
    y_true = test["label"].tolist()
    y_rf = [pred_map[p] for p in test["point_id"]]

    present = [c for c in CLASSES if c in set(data["label"])]
    rf_m = metrics(y_true, y_rf, present)

    # Honest comparison on the same test points, as floating vegetation vs not.
    bin_true = ["floating" if y == "hyacinth" else "not" for y in y_true]
    bin_rf = ["floating" if y == "hyacinth" else "not" for y in y_rf]
    bin_rule = ["floating" if v > NDVI_RULE else "not" for v in test["NDVI"]]
    rf_m["binary_accuracy"] = round(accuracy_score(bin_true, bin_rf), 3)
    rule_m = metrics(bin_true, bin_rule, ["floating", "not"])

    write_metrics({
        "rf": {
            **rf_m,
            "n_train": len(train),
            "n_test": len(test),
            "bands": BANDS,
            "trees": 100,
            "split": "70/30 stratified by label",
        },
        "ndvi_rule": {**rule_m, "threshold": NDVI_RULE,
                      "note": "floating vegetation vs not, same test points"},
        "classifier_used": "rf",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    })

    print(f"Train {len(train)}, test {len(test)}")
    print(f"RF overall accuracy: {rf_m['accuracy']:.1%}")
    for c, f in rf_m["f1"].items():
        print(f"  F1 {c}: {f:.2f}")
    print("Confusion matrix (rows true, cols predicted):", present)
    for c, row in zip(present, rf_m["confusion_matrix"]["rows_true_cols_pred"]):
        print(f"  {c:<9} {row}")
    print(f"Floating vs not, same test points: RF {rf_m['binary_accuracy']:.1%}, "
          f"NDVI > {NDVI_RULE} rule {rule_m['accuracy']:.1%}")


if __name__ == "__main__":
    main()
