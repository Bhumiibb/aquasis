"""Region profiles: everything specific to one river and city, read from regions/<id>.toml.

    region = load_region("pune")
    region.bbox, region.utm_crs, region.jurisdiction_for("MM-14"), region.stretch_id(0)

load_region validates the file and raises RegionError with a clear message, so a new
city's profile fails early instead of halfway through the pipeline.
"""

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from aquasis.geo import FLOWS, utm_epsg

REGIONS_DIR = Path(__file__).resolve().parents[2] / "regions"
DEFAULT_REGION = "pune"


class RegionError(ValueError):
    """A region profile is missing a field or has an impossible value."""


@dataclass(frozen=True)
class NameRule:
    include: tuple
    exclude: tuple = ()


@dataclass(frozen=True)
class Jurisdiction:
    name: str
    full_name: str
    first: str
    last: str
    hints: tuple = ()


@dataclass(frozen=True)
class Language:
    code: str
    name: str
    label: str
    script: str
    script_range: tuple
    by: str
    about: str
    tonnes: str

    @property
    def script_pattern(self):
        lo, hi = self.script_range
        return f"[{re.escape(lo)}-{re.escape(hi)}]"


@dataclass(frozen=True)
class Region:
    id: str
    city: str
    river: str
    country: str
    bbox: tuple
    timezone: str
    weather_point: tuple
    dry_months: tuple
    first_year: int
    last_year: int
    stretch_prefix: str
    data_subdir: str
    flow: str
    upstream: NameRule
    downstream: NameRule
    tributary: NameRule | None
    end_after_place: str | None
    end_after_m: float
    confluence_label: str
    hotspot_name: str
    hotspot_ids: tuple
    mock_places: tuple
    jurisdictions: tuple
    places: dict = field(default_factory=dict)
    language: Language | None = None
    labelling: dict = field(default_factory=dict)
    dispatch_order: tuple = ()  # body short names, in the order the note lists them
    train_end: str = ""  # forecast trains on base dates up to this day, tests after it

    # Derived values
    @property
    def hotspot_label(self):
        """MM-27 and MM-28"""
        ids = [str(i) for i in self.hotspot_ids]
        return " and ".join(ids) if len(ids) <= 2 else ", ".join(ids[:-1]) + " and " + ids[-1]

    @property
    def test_label(self):
        """Years after train_end, e.g. 2025-26."""
        first = int(self.train_end[:4]) + 1
        return str(first) if first >= self.last_year else f"{first}-{str(self.last_year)[2:]}"

    @property
    def utm_crs(self):
        return f"EPSG:{utm_epsg(self.bbox)}"

    @property
    def years(self):
        return list(range(self.first_year, self.last_year + 1))

    @property
    def tagline(self):
        return f"{self.river} river observatory, {self.city}"

    @property
    def body_names(self):
        """Short body name -> full name, upstream to downstream."""
        return {j.name: j.full_name for j in self.jurisdictions}

    def stretch_id(self, index):
        """Stretch id for a 0-based index along the river, e.g. MM-01."""
        return f"{self.stretch_prefix}-{index + 1:02d}"

    def stretch_number(self, stretch_id):
        prefix, _, num = str(stretch_id).rpartition("-")
        if prefix != self.stretch_prefix or not num.isdigit():
            raise RegionError(f"{stretch_id!r} is not a {self.stretch_prefix}-NN stretch id")
        return int(num)

    def jurisdiction_for(self, stretch_id):
        n = self.stretch_number(stretch_id)
        for j in self.jurisdictions:
            if self.stretch_number(j.first) <= n <= self.stretch_number(j.last):
                return j.name
        return "unassigned"

    @property
    def stretch_id_pattern(self):
        return rf"{re.escape(self.stretch_prefix)}-\d{{2,}}"


def _need(table, key, where):
    if key not in table:
        raise RegionError(f"region profile: missing '{key}' in [{where}]")
    return table[key]


def _rule(raw, where):
    if raw is None:
        return None
    include = tuple(raw.get("include", ()))
    if not include:
        raise RegionError(f"region profile: [{where}] needs at least one include term")
    return NameRule(include=include, exclude=tuple(raw.get("exclude", ())))


def parse_region(data):
    """Build a Region from a parsed TOML dict, validating as it goes."""
    r = _need(data, "region", "top level")
    ch = _need(data, "channel", "top level")
    hs = _need(data, "hotspot", "top level")

    bbox = tuple(float(v) for v in _need(r, "bbox", "region"))
    if len(bbox) != 4 or not (bbox[0] < bbox[2] and bbox[1] < bbox[3]):
        raise RegionError("region profile: bbox must be [west, south, east, north] with "
                          "west < east and south < north")
    months = tuple(int(m) for m in _need(r, "dry_months", "region"))
    if not months or any(m < 1 or m > 12 for m in months) or len(set(months)) != len(months):
        raise RegionError("region profile: dry_months must be distinct months 1-12")
    first, last = int(_need(r, "first_year", "region")), int(_need(r, "last_year", "region"))
    if first > last:
        raise RegionError("region profile: first_year is after last_year")
    flow = _need(ch, "flow", "channel")
    if flow not in FLOWS:
        raise RegionError(f"region profile: flow must be one of {FLOWS}")

    jurisdictions = tuple(
        Jurisdiction(name=_need(j, "name", "jurisdictions"),
                     full_name=j.get("full_name", j["name"]),
                     first=_need(j, "first", "jurisdictions"),
                     last=_need(j, "last", "jurisdictions"),
                     hints=tuple(j.get("hints", ())))
        for j in data.get("jurisdictions", [])
    )
    if not jurisdictions:
        raise RegionError("region profile: add at least one [[jurisdictions]] table")

    lang = data.get("language")
    language = None
    if lang:
        language = Language(
            code=_need(lang, "code", "language"), name=_need(lang, "name", "language"),
            label=lang.get("label", lang["name"]), script=lang.get("script", ""),
            script_range=tuple(_need(lang, "script_range", "language")),
            by=lang.get("by", "Clear by"), about=lang.get("about", "about"),
            tonnes=lang.get("tonnes", "t"),
        )

    region = Region(
        id=_need(r, "id", "region"),
        city=_need(r, "city", "region"),
        river=_need(r, "river", "region"),
        country=r.get("country", ""),
        bbox=bbox,
        timezone=r.get("timezone", "UTC"),
        weather_point=tuple(float(v) for v in r.get("weather_point",
                                                    ((bbox[1] + bbox[3]) / 2,
                                                     (bbox[0] + bbox[2]) / 2))),
        dry_months=months,
        first_year=first,
        last_year=last,
        stretch_prefix=_need(r, "stretch_prefix", "region"),
        data_subdir=r.get("data_subdir", r["id"]),
        flow=flow,
        upstream=_rule(_need(ch, "upstream", "channel"), "channel.upstream"),
        downstream=_rule(_need(ch, "downstream", "channel"), "channel.downstream"),
        tributary=_rule(ch.get("tributary"), "channel.tributary"),
        end_after_place=ch.get("end_after_place"),
        end_after_m=float(ch.get("end_after_m", 0)),
        confluence_label=ch.get("confluence_label", "Confluence"),
        hotspot_name=_need(hs, "name", "hotspot"),
        hotspot_ids=tuple(_need(hs, "stretch_ids", "hotspot")),
        mock_places=tuple(hs.get("mock_places", ())),
        jurisdictions=jurisdictions,
        places={k: tuple(v) for k, v in data.get("places", {}).items()},
        language=language,
        labelling={k: [tuple(w) for w in v] for k, v in data.get("labelling", {}).items()},
        # Default: downstream body first, since mats pile up downstream
        dispatch_order=tuple(data.get("dispatch", {}).get(
            "order", [j.name for j in reversed(jurisdictions)])),
        train_end=str(r.get("train_end", f"{last - 2}-12-31")),
    )
    for sid in region.hotspot_ids + tuple(x for j in jurisdictions for x in (j.first, j.last)):
        region.stretch_number(sid)  # raises on a malformed id
    if sorted(region.dispatch_order) != sorted(j.name for j in jurisdictions):
        raise RegionError("region profile: [dispatch] order must list every jurisdiction "
                          "name exactly once")
    if not (first - 1 <= int(region.train_end[:4]) < last):
        raise RegionError("region profile: train_end must fall before last_year")
    return region


def propose_ranges(places, stretch_ids, jurisdictions):
    """Contiguous stretch ranges per body from OSM place names and each body's hints.

    Bodies are upstream to downstream. A body takes every stretch up to the last one whose
    place matches its hints; the last body takes the rest. For checking a new profile.
    """
    ranges, prev = {}, -1
    for k, j in enumerate(jurisdictions):
        if k == len(jurisdictions) - 1:
            if prev + 1 < len(places):
                ranges[j.name] = (stretch_ids[prev + 1], stretch_ids[-1])
            break
        hits = [i for i, p in enumerate(places)
                if i > prev and any(h.lower() in str(p).lower() for h in j.hints)]
        last = max(hits, default=prev)
        if last > prev:
            ranges[j.name] = (stretch_ids[prev + 1], stretch_ids[last])
        prev = last
    return ranges


def region_path(region_id):
    return REGIONS_DIR / f"{region_id}.toml"


def load_region(region_id_or_path=DEFAULT_REGION):
    """Load regions/<id>.toml (or a path to a .toml file) and validate it."""
    p = Path(str(region_id_or_path))
    path = p if p.suffix == ".toml" else region_path(str(region_id_or_path))
    if not path.exists():
        known = sorted(x.stem for x in REGIONS_DIR.glob("*.toml"))
        raise RegionError(f"no region profile at {path}; known regions: {', '.join(known)}")
    with path.open("rb") as f:
        return parse_region(tomllib.load(f))
