"""UTM zones, OSM river-name matching and the centreline's end points."""

import pytest

from aquasis.geo import FLOWS, end_points, name_matches, utm_epsg


@pytest.mark.parametrize("bbox, epsg", [
    ((73.78, 18.48, 74.00, 18.62), 32643),  # Pune
    ((-0.20, 51.45, 0.00, 51.55), 32630),   # London, zone 30N
    ((-74.2, 4.5, -74.0, 4.8), 32618),      # Bogota, zone 18N
    ((28.0, -26.3, 28.2, -26.1), 32735),    # Johannesburg, zone 35S
    ((179.5, 10.0, 179.9, 10.2), 32660),    # last zone
])
def test_utm_epsg(bbox, epsg):
    assert utm_epsg(bbox) == epsg


# The original Pune rules, kept here to prove the profile reproduces them exactly
def is_mula(n):
    n = n.lower()
    return "mula" in n and "mutha" not in n


def is_mula_mutha(n):
    n = n.lower().replace(" ", "")
    return "mula-mutha" in n or "mulamutha" in n


def is_mutha(n):
    n = n.lower()
    return "mutha" in n and "mula" not in n


NAMES = ["Mula", "Mula River", "mula nadi", "Mutha", "Mutha River", "Mula-Mutha",
         "Mula Mutha", "MULAMUTHA", "Mula - Mutha", "Pavana", "Indrayani", "", "Ram Nadi"]


@pytest.mark.parametrize("name", NAMES)
def test_pune_rules_match_the_original_functions(pune, name):
    ch = pune
    assert name_matches(name, ch.upstream.include, ch.upstream.exclude) == is_mula(name)
    assert name_matches(name, ch.downstream.include, ch.downstream.exclude) == is_mula_mutha(name)
    assert name_matches(name, ch.tributary.include, ch.tributary.exclude) == is_mutha(name)


def test_name_matches_handles_missing_names():
    assert not name_matches(None, ["river"])
    assert name_matches("Example River", ["example river"])
    assert name_matches("Example  River", ["exampleriver"])  # spaces ignored


NODES_UP = [(0, 5), (3, 9), (6, 1)]
NODES_DOWN = [(4, 4), (9, 2), (7, 8)]


@pytest.mark.parametrize("flow, start, end", [
    ("west_to_east", (0, 5), (9, 2)),
    ("east_to_west", (6, 1), (4, 4)),
    ("south_to_north", (6, 1), (7, 8)),
    ("north_to_south", (3, 9), (9, 2)),
])
def test_end_points_follow_the_flow(flow, start, end):
    assert end_points(NODES_UP, NODES_DOWN, flow) == (start, end)


def test_end_points_rejects_unknown_flow():
    with pytest.raises(ValueError):
        end_points(NODES_UP, NODES_DOWN, "uphill")
    assert len(FLOWS) == 4
