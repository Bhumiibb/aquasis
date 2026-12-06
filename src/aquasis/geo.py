"""Small geographic helpers with no I/O."""

FLOWS = ("west_to_east", "east_to_west", "north_to_south", "south_to_north")


def utm_epsg(bbox):
    """EPSG code of the WGS84 UTM zone at the centre of bbox (west, south, east, north)."""
    west, south, east, north = bbox
    lon = (west + east) / 2
    lat = (south + north) / 2
    zone = min(int((lon + 180) // 6) + 1, 60)
    return (32600 if lat >= 0 else 32700) + zone


def name_matches(name, include, exclude=()):
    """True when an OSM name contains any include term and no exclude term.

    Case-insensitive. Include terms are also tried against the name with its spaces
    removed, so the term "mulamutha" matches "Mula Mutha".
    """
    n = str(name or "").lower()
    squashed = n.replace(" ", "")
    if any(term.lower() in n for term in exclude):
        return False
    return any(term.lower() in n or term.lower() in squashed for term in include)


def end_points(upstream_nodes, downstream_nodes, flow):
    """Start node (upstream end) and end node (downstream end) for the flow direction.

    Nodes are (x, y) in a projected CRS, so x grows east and y grows north.
    """
    if flow not in FLOWS:
        raise ValueError(f"flow must be one of {FLOWS}, not {flow!r}")
    axis = 0 if flow in ("west_to_east", "east_to_west") else 1
    rising = flow in ("west_to_east", "south_to_north")
    if rising:
        start = min(upstream_nodes, key=lambda n: n[axis])
        end = max(downstream_nodes, key=lambda n: n[axis])
    else:
        start = max(upstream_nodes, key=lambda n: n[axis])
        end = min(downstream_nodes, key=lambda n: n[axis])
    return start, end
