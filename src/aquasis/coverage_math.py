"""Earth Engine pixel sums to coverage rows. No I/O and no Earth Engine import.

Each row from Earth Engine has date, stretch_id and three pixel counts at 10 m:
total (pixels in the stretch), valid (clear after Cloud Score+) and floating (classified
as floating vegetation among the valid ones).
"""

import pandas as pd

COLUMNS = ["date", "stretch_id", "pct", "valid_pixel_frac", "floating_m2"]
MIN_VALID = 0.6  # a stretch-pass is kept only when at least 60% of its pixels are clear
PIXEL_M2 = 100.0  # one 10 m Sentinel-2 pixel


def to_frame(rows):
    """Pixel-sum rows to coverage rows: pct, valid_pixel_frac and floating_m2."""
    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=COLUMNS)
    for c in ("total", "valid", "floating"):
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    df["valid_pixel_frac"] = (df["valid"] / df["total"].where(df["total"] > 0)).fillna(0.0)
    df["pct"] = (df["floating"] / df["valid"].where(df["valid"] > 0)).fillna(0.0)
    df["floating_m2"] = df["floating"] * PIXEL_M2
    df["date"] = pd.to_datetime(df["date"])
    return df[COLUMNS].sort_values(["date", "stretch_id"]).reset_index(drop=True)


def keep_valid(df, min_valid=MIN_VALID):
    """Stretch-passes clear enough to trust, sorted by date and stretch."""
    kept = df[df["valid_pixel_frac"] >= min_valid].sort_values(["date", "stretch_id"])
    return kept.reset_index(drop=True)


def channel_coverage(day):
    """Whole-channel coverage on one pass: floating area over clear channel area.

    day has floating_m2, valid_pixel_frac and area_m2 (stretch area) per stretch.
    """
    clear_m2 = (day["valid_pixel_frac"] * day["area_m2"]).sum()
    return float(day["floating_m2"].sum() / clear_m2) if clear_m2 else 0.0
