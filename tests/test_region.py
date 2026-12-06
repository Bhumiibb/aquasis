"""Region profiles: both shipped profiles load, and broken profiles fail with a clear reason."""

import copy
import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from aquasis.region import (REGIONS_DIR, RegionError, load_region, parse_region,
                            propose_ranges)

ROOT = Path(__file__).resolve().parent.parent


def raw(region_id):
    with (REGIONS_DIR / f"{region_id}.toml").open("rb") as f:
        return tomllib.load(f)


def test_pune_profile(pune):
    assert pune.city == "Pune" and pune.river == "Mula-Mutha"
    assert pune.utm_crs == "EPSG:32643"
    assert pune.years == list(range(2019, 2027))
    assert pune.tagline == "Mula-Mutha river observatory, Pune"
    assert pune.data_subdir == ""
    assert pune.hotspot_ids == ("MM-27", "MM-28")
    assert pune.hotspot_label == "MM-27 and MM-28"
    assert pune.train_end == "2024-12-31" and pune.test_label == "2025-26"
    assert pune.dispatch_order == ("PMC", "PCMC", "Khadki Cantonment")
    assert pune.language.code == "mr" and pune.language.label == "मराठी"


@pytest.mark.parametrize("sid, body", [
    ("MM-01", "PCMC"), ("MM-12", "PCMC"), ("MM-13", "Khadki Cantonment"),
    ("MM-19", "Khadki Cantonment"), ("MM-20", "PMC"), ("MM-31", "PMC"), ("MM-32", "unassigned"),
])
def test_pune_jurisdictions(pune, sid, body):
    assert pune.jurisdiction_for(sid) == body


def test_stretch_ids(pune):
    assert pune.stretch_id(0) == "MM-01"
    assert pune.stretch_id(26) == "MM-27"
    assert pune.stretch_number("MM-27") == 27
    with pytest.raises(RegionError):
        pune.stretch_number("RV-27")
    with pytest.raises(RegionError):
        pune.stretch_number("MM-x")


def test_template_profile_is_valid_and_not_pune(template):
    assert template.data_subdir == "template"
    assert template.language is None
    assert template.utm_crs.startswith("EPSG:326")
    assert template.dispatch_order == ("City corporation", "Upstream council")
    assert template.train_end == "2024-12-31"


def test_every_shipped_profile_loads():
    for path in REGIONS_DIR.glob("*.toml"):
        assert load_region(path).id == path.stem


def test_unknown_region_lists_known_ones():
    with pytest.raises(RegionError, match="pune"):
        load_region("atlantis")


def broken(change):
    data = copy.deepcopy(raw("pune"))
    change(data)
    return data


@pytest.mark.parametrize("change, message", [
    (lambda d: d["region"].update(bbox=[74.0, 18.48, 73.78, 18.62]), "bbox"),
    (lambda d: d["region"].update(dry_months=[1, 1, 2]), "dry_months"),
    (lambda d: d["region"].update(dry_months=[0, 13]), "dry_months"),
    (lambda d: d["region"].update(first_year=2030), "first_year"),
    (lambda d: d["channel"].update(flow="uphill"), "flow"),
    (lambda d: d["channel"]["upstream"].update(include=[]), "include"),
    (lambda d: d.pop("jurisdictions"), "jurisdictions"),
    (lambda d: d["region"].pop("city"), "city"),
    (lambda d: d.update(dispatch={"order": ["PMC"]}), "dispatch"),
    (lambda d: d["hotspot"].update(stretch_ids=["MM-x"]), "MM-x"),
    (lambda d: d["region"].update(train_end="2030-12-31"), "train_end"),
])
def test_broken_profiles_fail_early(change, message):
    with pytest.raises(RegionError, match=message):
        parse_region(broken(change))


def test_defaults_when_optional_fields_are_missing():
    data = broken(lambda d: [d["region"].pop(k) for k in ("weather_point", "data_subdir",
                                                           "train_end")] and d.pop("dispatch"))
    r = parse_region(data)
    assert r.data_subdir == "pune"
    assert r.weather_point == pytest.approx((18.55, 73.89))
    assert r.dispatch_order == ("PMC", "Khadki Cantonment", "PCMC")  # downstream first
    assert r.train_end == "2024-12-31"


def test_propose_ranges_from_place_hints(pune):
    places = ["Sangvi", "Dapodi", "Bopodi", "Khadki", "Shivajinagar", "Mundhwa"]
    ids = [pune.stretch_id(i) for i in range(len(places))]
    assert propose_ranges(places, ids, pune.jurisdictions) == {
        "PCMC": ("MM-01", "MM-02"),
        "Khadki Cantonment": ("MM-03", "MM-04"),
        "PMC": ("MM-05", "MM-06"),
    }


def test_propose_ranges_without_hits_gives_everything_to_the_last_body(template):
    ids = [template.stretch_id(i) for i in range(3)]
    assert propose_ranges(["a", "b", "c"], ids, template.jurisdictions) == {
        "City corporation": ("RV-01", "RV-03")}


def test_config_follows_aquasis_region():
    """config.py puts another region's data in its own folders."""
    code = "import config; print(config.REGION.id, config.DATA_PROCESSED.name, config.UTM)"
    env = {**os.environ, "AQUASIS_REGION": "template", "PYTHONPATH": str(ROOT / "src")}
    out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True,
                         text=True, cwd=ROOT, check=True).stdout.split()
    assert out[0] == "template" and out[1] == "template" and out[2].startswith("EPSG:")
