"""M2: river channel mask, one upstream-to-downstream centreline, ~1 km stretches.

The river names, flow direction, end point and civic bodies come from the region profile
(regions/<id>.toml); for Pune that is the Mula entering from the west and the Mula-Mutha
leaving to the east, past Kharadi.

Outputs
  data/processed/stretches.geojson    channel polygon piece per stretch (for Earth Engine)
  data/processed/centrelines.geojson  centreline segment per stretch (for the map and ribbon)
  outputs/stretches.png               quick visual check in DESIGN.md colours
"""

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import geopandas as gpd  # noqa: E402
import networkx as nx  # noqa: E402
import osmnx as ox  # noqa: E402
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box  # noqa: E402
from shapely.ops import split, substring, unary_union  # noqa: E402

import config  # noqa: E402
from aquasis.geo import end_points, name_matches  # noqa: E402
from aquasis.region import propose_ranges  # noqa: E402

REGION = config.REGION
UTM = config.UTM
LINE_BUFFER_M = 35  # where OSM has only a river line
SHRINK_M = 10  # inward buffer against bank and bridge mixed pixels
CORRIDOR_M = 150  # keep only water this close to the centreline
CUT_HALF_M = 160  # half-length of the perpendicular cuts between stretches
STRETCH_M = 1000
GAP_SNAP_M = 80  # join OSM line pieces whose ends are this close
MIN_WIDTH_M = 40
SUBURB_MAX_M = 1500  # prefer suburb names (Aundh, Dapodi) over small neighbourhoods
POLY_FRAC_MIN = 0.5  # below this share of OSM-polygon area, the width is not measured

# Jurisdiction ranges come from the region profile. For Pune they were confirmed by the
# user on 6 Dec 2026; approximate, since the Mula is itself the PMC / PCMC boundary along
# several stretches.

ox.settings.cache_folder = str(config.OSMNX_CACHE)
ox.settings.use_cache = True


def bbox_utm():
    w, s, e, n = config.BBOX
    return gpd.GeoSeries([box(w, s, e, n)], crs="EPSG:4326").to_crs(UTM).iloc[0]


def load_osm():
    """OSM returns whole ways that cross the box (Pune's Mula runs far west): clip to BBOX."""
    frame = bbox_utm()

    ways = ox.features_from_bbox(config.BBOX, {"waterway": "river"})
    ways = ways[ways.geometry.geom_type.isin(["LineString", "MultiLineString"])].to_crs(UTM)
    ways["geometry"] = ways.geometry.intersection(frame)
    ways = ways[~ways.geometry.is_empty].explode(index_parts=False)
    ways = ways[ways.geometry.geom_type == "LineString"]
    ways["name"] = ways.get("name").fillna("")

    water = ox.features_from_bbox(config.BBOX, {"water": "river"})
    water = water[water.geometry.geom_type.isin(["Polygon", "MultiPolygon"])]
    if "natural" in water.columns:
        water = water[water["natural"] == "water"]
    water = water.to_crs(UTM)
    water["geometry"] = water.geometry.intersection(frame)
    water = water[~water.geometry.is_empty]

    places = ox.features_from_bbox(config.BBOX, {"place": ["suburb", "neighbourhood"]})
    places = places[places.get("name").notna()].to_crs(UTM)
    places["geometry"] = places.geometry.representative_point()
    places = places[places.within(frame)]
    return ways, water, places[["name", "place", "geometry"]]


def nearest_place(places, pt):
    """Nearest suburb; a neighbourhood only when no suburb lies within SUBURB_MAX_M."""
    if not len(places):
        return ""
    suburbs = places[places["place"] == "suburb"]
    if len(suburbs):
        d = suburbs.distance(pt)
        if d.min() <= SUBURB_MAX_M:
            return suburbs.loc[d.idxmin(), "name"]
    return places.loc[places.distance(pt).idxmin(), "name"]


def is_upstream(name):
    """Pune: "Mula" but not "Mutha"."""
    return name_matches(name, REGION.upstream.include, REGION.upstream.exclude)


def is_downstream(name):
    """Pune: "Mula-Mutha" or "Mula Mutha"."""
    return name_matches(name, REGION.downstream.include, REGION.downstream.exclude)


def is_tributary(name):
    """Pune: "Mutha" but not "Mula" (meets the main line at the Sangam)."""
    t = REGION.tributary
    return bool(t) and name_matches(name, t.include, t.exclude)


def build_centreline(ways, places):
    """Upstream river's first node to downstream river's last node, through the OSM line
    network (Pune: westmost Mula end to eastmost Mula-Mutha end)."""
    main = ways[ways["name"].map(lambda n: is_upstream(n) or is_downstream(n))]
    graph = nx.Graph()
    for geom in main.geometry:
        coords = [(round(x, 1), round(y, 1)) for x, y in geom.coords]
        for a, b in zip(coords[:-1], coords[1:]):
            graph.add_edge(a, b, weight=math.dist(a, b))

    # Bridge small gaps between OSM pieces (end nodes only, across components).
    comp = {n: i for i, c in enumerate(nx.connected_components(graph)) for n in c}
    ends = [n for n in graph.nodes if graph.degree(n) == 1]
    for a in ends:
        best = min(
            (n for n in graph.nodes if comp[n] != comp[a]),
            key=lambda n: math.dist(a, n),
            default=None,
        )
        if best is not None and math.dist(a, best) <= GAP_SNAP_M:
            graph.add_edge(a, best, weight=math.dist(a, best))

    up_nodes = {
        (round(x, 1), round(y, 1))
        for g in main[main["name"].map(is_upstream)].geometry
        for x, y in g.coords
    }
    down_nodes = {
        (round(x, 1), round(y, 1))
        for g in main[main["name"].map(is_downstream)].geometry
        for x, y in g.coords
    }
    if not up_nodes or not down_nodes:
        raise RuntimeError("No OSM waterway=river line matches the [channel] upstream or "
                           "downstream names in the region profile; check them with "
                           "src/check_services.py, which lists the river names in BBOX.")
    start, end = end_points(up_nodes, down_nodes, REGION.flow)
    path = nx.shortest_path(graph, start, end, weight="weight")
    line = LineString(path)

    if REGION.end_after_place:  # Pune: stop 1.5 km past Kharadi
        stop = places[places["name"].str.lower().str.contains(REGION.end_after_place.lower(),
                                                               regex=False)]
        if len(stop):
            cut = line.project(stop.geometry.iloc[0]) + REGION.end_after_m
            if cut < line.length:
                line = substring(line, 0, cut)
    return line


def build_channel(line, water):
    corridor = line.buffer(CORRIDOR_M)
    polys = water[water.intersects(corridor)]
    poly_union = unary_union(list(polys.geometry)).intersection(corridor)
    uncovered = line.difference(poly_union.buffer(10))
    line_part = uncovered.buffer(LINE_BUFFER_M) if not uncovered.is_empty else Polygon()
    channel = unary_union([poly_union, line_part]).intersection(corridor)
    shrunk = channel.buffer(-SHRINK_M)
    return channel, shrunk, poly_union, len(polys), uncovered.length


def cut_lines(line, n, seg):
    cuts = []
    for i in range(1, n):
        d = i * seg
        p = line.interpolate(d)
        a = line.interpolate(max(d - 10, 0))
        b = line.interpolate(min(d + 10, line.length))
        dx, dy = b.x - a.x, b.y - a.y
        norm = math.hypot(dx, dy) or 1.0
        nx_, ny_ = -dy / norm, dx / norm
        cuts.append(
            LineString(
                [(p.x - nx_ * CUT_HALF_M, p.y - ny_ * CUT_HALF_M),
                 (p.x + nx_ * CUT_HALF_M, p.y + ny_ * CUT_HALF_M)]
            )
        )
    return unary_union(cuts)


def split_channel(channel, line, n, seg):
    """Cut the channel at each stretch boundary; give each piece to the stretch it sits on."""
    cutter = cut_lines(line, n, seg)
    parts = list(channel.geoms) if isinstance(channel, MultiPolygon) else [channel]
    buckets = [[] for _ in range(n)]
    for part in parts:
        if part.is_empty:
            continue
        pieces = split(part, cutter).geoms if n > 1 else [part]
        for piece in pieces:
            idx = min(int(line.project(piece.representative_point()) // seg), n - 1)
            buckets[idx].append(piece)
    return [unary_union(b) if b else Polygon() for b in buckets]


def confluence_point(ways, line):
    """Where the tributary meets the main line: its end nearest the centreline
    (Pune: the Mutha joining the Mula at the Sangam). None without a tributary."""
    trib = ways[ways["name"].map(is_tributary)]
    best, best_d = None, float("inf")
    for geom in trib.geometry:
        for pt in (Point(geom.coords[0]), Point(geom.coords[-1])):
            d = line.distance(pt)
            if d < best_d:
                best, best_d = pt, d
    return best if best_d < 500 else None


def jurisdiction_for(idx):
    return REGION.jurisdiction_for(REGION.stretch_id(idx))


def build_stretches():
    ways, water, places = load_osm()
    line = build_centreline(ways, places)
    channel, shrunk, poly_union, n_polys, line_only_m = build_channel(line, water)

    n = max(1, round(line.length / STRETCH_M))
    seg = line.length / n
    pieces = split_channel(shrunk, line, n, seg)
    sangam = confluence_point(ways, line)
    sangam_idx = min(int(line.project(sangam) // seg), n - 1) if sangam else None

    rows = []
    for i in range(n):
        centre = substring(line, i * seg, (i + 1) * seg)
        mid = centre.interpolate(0.5, normalized=True)
        place = nearest_place(places, mid)
        area = pieces[i].area
        width = area / centre.length + 2 * SHRINK_M  # width before the inward shrink
        poly_frac = pieces[i].intersection(poly_union).area / area if area else 0.0
        measured = poly_frac >= POLY_FRAC_MIN
        rows.append(
            dict(
                stretch_id=REGION.stretch_id(i),
                order=i + 1,
                length_m=round(centre.length, 1),
                area_m2=round(area, 1),
                mean_width_m=round(width, 1),
                place=place,
                jurisdiction=jurisdiction_for(i),
                is_sangam=(i == sangam_idx),
                # Line-buffer stretches have an assumed 70 m width, so they are not
                # counted as wide enough until a measured width exists.
                width_source="OSM polygon" if measured else "assumed (line buffer)",
                wide_enough=bool(measured and width >= MIN_WIDTH_M),
                poly=pieces[i],
                line=centre,
            )
        )
    info = dict(
        centreline_km=line.length / 1000,
        osm_polygons=n_polys,
        line_only_km=line_only_m / 1000,
        channel_km2=shrunk.area / 1e6,
    )
    return rows, channel, line, info


def write_geojson(gdf, path):
    data = json.loads(gdf.to_crs("EPSG:4326").to_json(drop_id=True))
    data["metadata"] = {
        "jurisdiction": (
            "approximate; ranges confirmed by the user from OSM place names "
            "(the river is often itself the boundary between bodies)"
        ),
        "region": REGION.id,
        "crs_source": UTM,
        "built_from": "OSM water=river polygons plus waterway=river lines buffered "
        f"{LINE_BUFFER_M} m, shrunk {SHRINK_M} m",
    }
    path.write_text(json.dumps(data), encoding="utf-8")


def render_png(rows, line, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    sys.path.insert(0, str(config.ROOT))
    from ui import theme

    family = "sans-serif"
    font = config.FONTS / "AnekLatin-Variable.ttf"
    if font.exists():
        font_manager.fontManager.addfont(str(font))
        family = font_manager.FontProperties(fname=str(font)).get_name()

    polys = gpd.GeoSeries([r["poly"] for r in rows], crs=UTM)
    fig, ax = plt.subplots(figsize=(14, 7), dpi=150)
    fig.patch.set_facecolor(theme.GROUND)
    ax.set_facecolor(theme.GROUND)
    polys.plot(ax=ax, color=theme.RIVER, linewidth=0)
    gpd.GeoSeries([line], crs=UTM).plot(ax=ax, color=theme.INK, linewidth=0.4)
    for r in rows:
        x0, y0 = r["line"].coords[0]
        ax.plot([x0], [y0], marker="o", color=theme.INK_3, markersize=1.5)
        mid = r["line"].interpolate(0.5, normalized=True)
        colour = theme.INK_2 if r["wide_enough"] else theme.INK_3
        ax.annotate(
            r["stretch_id"], (mid.x, mid.y), xytext=(0, 9), textcoords="offset points",
            ha="center", fontsize=7, color=colour, family=family,
        )
    ax.set_axis_off()
    ax.set_aspect("equal")
    ax.text(
        0, 1.02, f"{REGION.river} stretches, upstream to downstream "
        f"({REGION.flow.replace('_', ' ')}). Grey ids: narrower than {MIN_WIDTH_M} m.",
        transform=ax.transAxes, fontsize=9, color=theme.INK_2, family=family,
    )
    fig.savefig(path, facecolor=theme.GROUND, bbox_inches="tight")
    plt.close(fig)


def propose_jurisdiction(rows):
    """Contiguous body ranges from place names and the profile's hints, for checking."""
    return propose_ranges([r["place"] for r in rows], [r["stretch_id"] for r in rows],
                          REGION.jurisdictions)


def main():
    rows, _channel, line, info = build_stretches()
    attrs = [{k: v for k, v in r.items() if k not in ("poly", "line")} for r in rows]
    stretches = gpd.GeoDataFrame(attrs, geometry=[r["poly"] for r in rows], crs=UTM)
    centres = gpd.GeoDataFrame(attrs, geometry=[r["line"] for r in rows], crs=UTM)
    config.DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    config.OUTPUTS.mkdir(parents=True, exist_ok=True)
    write_geojson(stretches, config.STRETCHES_GEOJSON)
    write_geojson(centres, config.CENTRELINES_GEOJSON)
    render_png(rows, line, config.OUTPUTS / "stretches.png")

    print(f"Centreline: {info['centreline_km']:.1f} km "
          f"({info['osm_polygons']} OSM river polygons used, "
          f"{info['line_only_km']:.1f} km covered by the {LINE_BUFFER_M} m line buffer only)")
    print(f"Stretches: {len(rows)}")
    print(f"Wide enough (>= {MIN_WIDTH_M} m): {sum(r['wide_enough'] for r in rows)}")
    print(f"Total channel area: {info['channel_km2']:.2f} km2 (after the {SHRINK_M} m shrink)")
    print()
    print("id     place                      width_m  source                 sangam")
    for r in rows:
        print(f"{r['stretch_id']}  {r['place'][:26]:<26} {r['mean_width_m']:>7.0f}  "
              f"{r['width_source']:<22} {'yes' if r['is_sangam'] else ''}")
    print()
    print("Jurisdiction from the region profile (approximate):")
    for j in REGION.jurisdictions:
        print(f"  {j.name}: {j.first} to {j.last}")
    if any(j.hints for j in REGION.jurisdictions):
        print("Proposed from OSM place names and the profile's hints, to check the profile:")
        for body, (a, b) in propose_jurisdiction(rows).items():
            print(f"  {body}: {a} to {b}")


if __name__ == "__main__":
    main()
