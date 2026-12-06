"""M0: prove every external service works. Prints PASS/FAIL and the error for each."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import config  # noqa: E402

REGION = config.REGION
LAT, LON = REGION.weather_point


def redact(text):
    """Keep keys out of printed errors."""
    text = str(text)
    if config.GEMINI_API_KEY:
        text = text.replace(config.GEMINI_API_KEY, "<GEMINI_API_KEY>")
    return text


def check_earth_engine():
    import ee

    if not config.EE_PROJECT:
        raise RuntimeError("EE_PROJECT is not set in .env")
    ee.Initialize(project=config.EE_PROJECT)
    count = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(ee.Geometry.Rectangle(list(config.BBOX)))
        .filterDate("2025-03-01", "2025-04-01")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", config.CLOUD_MAX))
        .size()
        .getInfo()
    )
    return f"{count} Sentinel-2 SR scenes over BBOX in March 2025 with cloud < {config.CLOUD_MAX}%"


def check_osmnx():
    import osmnx as ox

    ox.settings.cache_folder = str(config.OSMNX_CACHE)
    water = ox.features_from_bbox(config.BBOX, {"water": "river"})
    polys = water[
        water.geometry.geom_type.isin(["Polygon", "MultiPolygon"])
        & (water.get("natural") == "water")
    ]
    ways = ox.features_from_bbox(config.BBOX, {"waterway": "river"})
    lines = ways[ways.geometry.geom_type.isin(["LineString", "MultiLineString"])]
    names = set()
    for frame in (polys, lines):
        if "name" in frame.columns:
            names.update(frame["name"].dropna().unique())
    return (
        f"{len(polys)} river polygons, {len(lines)} waterway=river lines; "
        f"names: {', '.join(sorted(names)) or 'none'}"
    )


def check_open_meteo():
    import requests

    resp = requests.get(
        "https://archive-api.open-meteo.com/v1/archive",
        params={
            "latitude": LAT,
            "longitude": LON,
            "start_date": "2025-03-01",
            "end_date": "2025-03-31",
            "daily": "temperature_2m_mean",
            "timezone": REGION.timezone,
        },
        timeout=30,
    )
    resp.raise_for_status()
    daily = resp.json()["daily"]
    first = list(zip(daily["time"][:3], daily["temperature_2m_mean"][:3]))
    return f"{REGION.city} daily mean temperature, March 2025, first 3: " + ", ".join(
        f"{d} {t} C" for d, t in first
    )


def check_gemini():
    from google import genai

    if not config.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not set in .env")
    if not config.GEMINI_MODEL:
        raise RuntimeError("GEMINI_MODEL is not set in .env")
    client = genai.Client(api_key=config.GEMINI_API_KEY)
    reply = client.models.generate_content(model=config.GEMINI_MODEL, contents="Say OK")
    return f"{config.GEMINI_MODEL} replied: {(reply.text or '').strip()[:40]}"


CHECKS = [
    ("Earth Engine", check_earth_engine),
    ("osmnx", check_osmnx),
    ("Open-Meteo", check_open_meteo),
    ("Gemini", check_gemini),
]


def main():
    failed = 0
    for name, fn in CHECKS:
        try:
            detail = fn()
            print(f"PASS  {name}: {detail}")
        except Exception as exc:  # report every failure, keep going
            failed += 1
            print(f"FAIL  {name}: {type(exc).__name__}: {redact(exc)}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
