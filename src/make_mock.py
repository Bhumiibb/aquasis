"""M4: sample coverage with the exact schema of coverage.parquet, so UI work can continue.

Plausible dry-season curves peaking Mar-May, larger downstream, with peaks drifting
downstream by about 10 days between the upper river and the hotspot (Pune: the upper
Mula and Mundhwa). The app shows a "Sample data" chip whenever it uses this file. Never
mixed with real data.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import config  # noqa: E402

SEED = 42
REVISIT_DAYS = 5
KEEP_FRAC = 0.55  # share of passes that are clear enough
PEAK_DOY = 105  # mid-April
DRIFT_DAYS_PER_STRETCH = 0.5  # about 10 days from MM-07 to MM-27


def stretches():
    data = json.loads(config.STRETCHES_GEOJSON.read_text(encoding="utf-8"))
    return [f["properties"] for f in data["features"]]


def pass_dates(rng):
    r = config.REGION
    days = pd.date_range(f"{r.first_year}-01-02", f"{r.last_year}-11-30", freq=f"{REVISIT_DAYS}D")
    dry = days[days.month.isin(config.DRY_MONTHS)]
    return dry[rng.random(len(dry)) < KEEP_FRAC]


def seasonal(doy, peak, width=38.0):
    """Bell curve over the dry season; wraps across the new year."""
    d = (doy - peak + 182) % 365 - 182
    return np.exp(-0.5 * (d / width) ** 2)


def main():
    rng = np.random.default_rng(SEED)
    rows_meta = stretches()
    n = len(rows_meta)
    dates = pass_dates(rng)
    year_scale = {y: rng.uniform(0.7, 1.25) for y in config.YEARS}

    out = []
    for s in rows_meta:
        order = s["order"]
        base = 0.08 + 0.45 * (order / n) ** 1.3  # downstream stretches carry more
        mock_places = tuple(p.lower() for p in config.REGION.mock_places)
        hotspot = 1.35 if mock_places and s["place"].lower().startswith(mock_places) else 1.0
        for d in dates:
            doy = d.day_of_year
            amp = base * hotspot * year_scale[d.year]
            pct = amp * seasonal(doy, PEAK_DOY + DRIFT_DAYS_PER_STRETCH * order)
            pct += rng.normal(0, 0.025) + 0.01
            pct = float(np.clip(pct, 0, 0.92))
            valid = float(np.clip(rng.normal(0.9, 0.12), 0.3, 1.0))
            out.append(dict(
                date=d,
                stretch_id=s["stretch_id"],
                pct=round(pct, 4),
                valid_pixel_frac=round(valid, 3),
                floating_m2=round(pct * s["area_m2"] * valid, 1),
            ))

    df = pd.DataFrame(out)
    df = df[df["valid_pixel_frac"] >= 0.6].sort_values(["date", "stretch_id"])
    df = df[["date", "stretch_id", "pct", "valid_pixel_frac", "floating_m2"]]
    df.reset_index(drop=True).to_parquet(config.COVERAGE_MOCK_PARQUET, index=False)
    print(f"{len(df)} rows, {df['date'].nunique()} passes, {df['stretch_id'].nunique()} stretches "
          f"-> {config.COVERAGE_MOCK_PARQUET.relative_to(config.ROOT)}")
    peak = df.loc[df["pct"].idxmax()]
    print(f"Highest: {peak['stretch_id']} {peak['date']:%d %b %Y} {peak['pct']:.0%}")


if __name__ == "__main__":
    main()
