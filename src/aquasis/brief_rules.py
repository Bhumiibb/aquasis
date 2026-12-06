"""Facts for the dispatch note and the contract its model reply must meet. No I/O.

Everything region-specific (city, bodies, hotspot, second language) comes from a Region,
so the same rules write a note for any river profile.
"""

import json
import re

import pandas as pd

from aquasis.attribution import all_same_pass
from aquasis.biomass import biogas_m3, tonnes_for_stretch

EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿]")
NUMBER_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six",
                7: "seven", 8: "eight", 9: "nine", 10: "ten"}
TOP_N = 5


def fmt_date(d):
    """6 Dec 2026 (no leading zero)."""
    d = pd.Timestamp(d)
    return f"{d.day} {d:%b %Y}"


def join_and(items):
    items = [str(i) for i in items]
    if len(items) <= 2:
        return " and ".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def status_for(current, forecast, crosses, line):
    """Why a stretch is on the list, in words the note can reuse."""
    if crosses:
        return "forecast to cross the action line"
    if current >= line and forecast >= line:
        return "past the action line now and still forecast above it"
    if current >= line:
        return "past the action line now"
    return "below the action line"


def pick_stretches(merged, top_n=TOP_N):
    """Top stretches by forecast, every one forecast to cross the line, and the top
    stretch of each body, so every body gets an action. Upstream to downstream."""
    m = merged.sort_values("pct_forecast", ascending=False)
    return pd.concat([
        m.head(top_n),
        m[m["crosses_action_line"].astype(bool)],
        m.groupby("jurisdiction").head(1),
    ]).drop_duplicates("stretch_id").sort_values("order")


def stretch_facts(picked, region, action_line, kg_per_m2, m3_per_tonne):
    out = []
    names = region.body_names
    for r in picked.itertuples():
        tonnes = tonnes_for_stretch(r.pct_forecast, r.area_m2, kg_per_m2)
        out.append({
            "stretch_id": r.stretch_id,
            "place": r.place,
            "body": names.get(r.jurisdiction, r.jurisdiction),
            "current_pct": round(r.pct_current * 100),
            "forecast_pct": round(r.pct_forecast * 100),
            "forecast_date": fmt_date(r.forecast_date),
            "crosses_action_line": bool(r.crosses_action_line),
            "status": status_for(r.pct_current, r.pct_forecast, r.crosses_action_line,
                                 action_line),
            "est_wet_tonnes": int(round(tonnes)),
            "est_biogas_m3": biogas_m3(tonnes, m3_per_tonne),
            "is_hotspot": r.stretch_id in region.hotspot_ids,
        })
    return out


def attribution_facts(att, region):
    names = region.body_names
    top = att.iloc[0]
    links = []
    for juris in region.dispatch_order:
        b = att[att["jurisdiction"] == juris]
        if len(b):
            o = b.iloc[0]
            links.append({"body": names[juris], "stretch_id": o["stretch_id"],
                          "place": o["place"], "r": round(float(o["r"]), 2),
                          "lag_days": int(o["best_lag_days"])})
    hs = region.hotspot_name
    return {
        "target": f"{hs} (mean of {join_and(region.hotspot_ids)})",
        "strongest_link": {"stretch_id": top["stretch_id"], "place": top["place"],
                           "body": names.get(top["jurisdiction"], top["jurisdiction"]),
                           "r": round(float(top["r"]), 2),
                           "lag_days": int(top["best_lag_days"])},
        "strongest_link_per_body": links,
        "note": (f"Coverage at these stretches rises and falls with {hs} on the same pass; no "
                 "stretch shows a measurable lead at 5-day steps. Association, not proof."
                 if all_same_pass(att) else
                 f"lag_days is how many days the upstream stretch leads {hs}. "
                 "Association, not proof."),
    }


def next_monday(d):
    d = pd.Timestamp(d)
    return d + pd.Timedelta(days=(7 - d.weekday()) % 7)


def build_facts(forecast, stretches, att, region, action_line, kg_per_m2, m3_per_tonne):
    """All the numbers the note may use. forecast: forecast.csv rows; stretches: the
    stretch table (stretch_id, place, jurisdiction, area_m2, order); att: attribution.csv."""
    fc = forecast[forecast["base_date"] == forecast["base_date"].max()]
    cols = ["stretch_id", "place", "jurisdiction", "area_m2", "order"]
    merged = fc.merge(stretches[cols], on="stretch_id")
    picked = pick_stretches(merged)
    base = fc["base_date"].iloc[0]
    return {
        "pass_date": fmt_date(base),
        "week_of": fmt_date(next_monday(base)),
        "forecast_date": fmt_date(fc["forecast_date"].iloc[0]),
        "action_line_pct": round(action_line * 100),
        "stretches": stretch_facts(picked, region, action_line, kg_per_m2, m3_per_tonne),
        "attribution": attribution_facts(att, region),
        "assumptions": {
            "wet_kg_per_m2": kg_per_m2,
            "biogas_m3_per_wet_tonne": m3_per_tonne,
            "tonnes_basis": "forecast coverage x stretch area x wet_kg_per_m2",
        },
    }


# Prompt text
def bodies(region):
    """Full body names in dispatch order: the order the note's actions must follow."""
    names = region.body_names
    return [names[j] for j in region.dispatch_order]


def languages(region):
    """Language codes the reply must contain: English, plus the profile's language."""
    return ["en"] + ([region.language.code] if region.language else [])


def system_prompt(region):
    return (
        f"You write weekly dispatch notes for municipal river-cleaning crews in {region.city}. "
        "Use only the numbers given. Plain and specific, no hype, no emoji, no markdown. For "
        f"each body ({', '.join(bodies(region))}) say which stretch to clear first, by when, "
        "the expected tonnes, and why (forecast or upstream source). End with one line on "
        "sending the biomass to biogas or compost."
    )


def schema_text(region):
    b = bodies(region)
    n = len(b)
    word = NUMBER_WORDS.get(n, str(n))
    example_id = region.hotspot_ids[0]
    total = f"{word} actions in total" if n > 1 else "one action in total"
    audience = f"all {word} bodies" if n > 1 else "the body"
    lines = [
        "Return only this JSON object, nothing else:",
        "{",
        '  "en": {',
        f'    "summary": "two or three sentences for {audience}",',
        '    "actions": [',
        f'      {{"body": "{" | ".join(b)}", "stretch": "stretch_id and place",',
        '       "by": "a date from the facts, like 18 Dec 2026", '
        '"tonnes": <number from est_wet_tonnes>,',
        '       "reason": "one sentence: forecast or upstream link, with its numbers"}',
        "    ],",
        '    "closing": "one line on sending the biomass to biogas or compost"',
        "  }" + ("," if region.language else ""),
    ]
    if region.language:
        lang = region.language
        script = f" ({lang.script})" if lang.script else ""
        lines += [
            f'  "{lang.code}": {{same keys and the same actions in the same order, written in '
            f"{lang.name}{script};",
            f"         keep stretch ids like {example_id} and numbers in Western digits}}",
        ]
    lines.append("}")
    rules = (
        f"Exactly one action per body, {total}, in the order {', '.join(b)}. "
        "tonnes must be the est_wet_tonnes of the chosen stretch.\n"
        "For each body pick its stretch forecast to cross the action line if it has one, "
        "otherwise\nits stretch with the highest forecast_pct. Base the reason on the "
        "stretch's status, current\nand forecast coverage (for example \"71% covered now, "
        "still 44% by 18 Dec 2026, above the\n40% action line\"); never present falling "
        "coverage as the reason to clear. Mention the\nupstream link only as \"moves with "
        "<stretch> on the same pass (r = <r>)\"; never write\n\"lag\", and never claim a "
        "lead time."
    )
    return "\n".join(lines) + "\n" + rules


def prompt(facts, region):
    return ("Facts (JSON):\n" + json.dumps(facts, indent=2, ensure_ascii=False) + "\n\n"
            + schema_text(region))


# Validation of the model's reply
def parse_number(v):
    """A number from 12, 12.5, "about 1,200 t" ...; None when there is none."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"\d+(?:\.\d+)?", str(v).replace(",", ""))
    return float(m.group()) if m else None


def validate(out, facts, region):
    """Raise ValueError with a short reason if the reply breaks the contract."""
    langs = languages(region)
    if not isinstance(out, dict) or not set(langs) <= set(out):
        raise ValueError(f"missing one of {langs}")
    expected = bodies(region)
    ids = {s["stretch_id"] for s in facts["stretches"]}
    tonnes_ok = {s["est_wet_tonnes"] for s in facts["stretches"]}
    sid_pattern = re.compile(region.stretch_id_pattern)
    for lang in langs:
        part = out[lang]
        if not isinstance(part, dict) or not str(part.get("summary", "")).strip():
            raise ValueError(f"{lang}: empty summary")
        acts = part.get("actions")
        if not isinstance(acts, list) or len(acts) != len(expected):
            raise ValueError(f"{lang}: need exactly {len(expected)} actions")
        for a in acts:
            if not isinstance(a, dict) or not all(
                    str(a.get(k, "")).strip() for k in ("body", "stretch", "by", "reason")):
                raise ValueError(f"{lang}: action missing a field")
            sid = sid_pattern.search(str(a["stretch"]))
            if not sid or sid.group() not in ids:
                raise ValueError(f"{lang}: unknown stretch {a['stretch']!r}")
            t = parse_number(a.get("tonnes"))
            if t is None or int(round(t)) not in tonnes_ok:
                raise ValueError(f"{lang}: tonnes {a.get('tonnes')!r} not in the facts")
        if EMOJI.search(json.dumps(part, ensure_ascii=False)):
            raise ValueError(f"{lang}: contains emoji")
    got = [a["body"] for a in out["en"]["actions"]]
    if sorted(got) != sorted(expected):
        raise ValueError(f"en: bodies {got} are not exactly {expected}")
    if region.language:
        code = region.language.code
        if not re.search(region.language.script_pattern, out[code]["summary"]):
            raise ValueError(f"{code}: summary is not in {region.language.script or 'the script'}")
