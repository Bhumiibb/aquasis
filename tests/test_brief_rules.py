"""Facts for the dispatch note and the contract the model's reply must meet."""

import copy
import json
from pathlib import Path

import pandas as pd
import pytest

from aquasis import brief_rules as r

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("cur, fc, crosses, status", [
    (0.30, 0.45, True, "forecast to cross the action line"),
    (0.50, 0.45, False, "past the action line now and still forecast above it"),
    (0.50, 0.30, False, "past the action line now"),
    (0.10, 0.20, False, "below the action line"),
])
def test_status_for(cur, fc, crosses, status):
    assert r.status_for(cur, fc, crosses, 0.40) == status


def test_dates_and_lists():
    assert r.fmt_date("2026-12-04") == "4 Dec 2026"
    assert r.next_monday("2026-12-04") == pd.Timestamp("2026-12-07")  # a Friday
    assert r.next_monday("2026-12-07") == pd.Timestamp("2026-12-07")  # already Monday
    assert r.join_and(["A"]) == "A"
    assert r.join_and(["A", "B"]) == "A and B"
    assert r.join_and(["A", "B", "C"]) == "A, B and C"


@pytest.mark.parametrize("value, number", [
    (12, 12.0), (12.6, 12.6), ("about 1,200 t", 1200.0), ("12.5", 12.5), ("none", None),
    (True, None),
])
def test_parse_number(value, number):
    assert r.parse_number(value) == number


@pytest.fixture
def facts(forecast, stretches, attribution, template, cfg):
    return r.build_facts(forecast, stretches, attribution, template, cfg.ACTION_LINE,
                         cfg.WET_KG_PER_M2, cfg.BIOGAS_M3_PER_T)


def test_build_facts_gives_every_body_a_stretch(facts, template):
    bodies = {s["body"] for s in facts["stretches"]}
    assert bodies == set(r.bodies(template))
    ids = [s["stretch_id"] for s in facts["stretches"]]
    assert ids == sorted(ids)  # upstream to downstream
    assert "RV-08" in ids  # forecast to cross
    crossing = next(s for s in facts["stretches"] if s["stretch_id"] == "RV-08")
    assert crossing["status"] == "forecast to cross the action line"
    assert crossing["est_wet_tonnes"] == round(0.44 * 50_000 * 3.8 / 1000)
    assert [s["is_hotspot"] for s in facts["stretches"] if s["stretch_id"] in ("RV-09", "RV-10")] \
        == [True, True]
    assert facts["action_line_pct"] == 40
    assert facts["attribution"]["target"] == "Lower reach (mean of RV-09 and RV-10)"
    assert "same pass" in facts["attribution"]["note"]


def reply(facts, region):
    """A reply that meets the contract."""
    by_body = {}
    for s in facts["stretches"]:
        by_body.setdefault(s["body"], s)
    acts = [{"body": b, "stretch": f"{by_body[b]['stretch_id']} {by_body[b]['place']}",
             "by": facts["forecast_date"], "tonnes": by_body[b]["est_wet_tonnes"],
             "reason": "Forecast to rise."} for b in r.bodies(region)]
    out = {"en": {"summary": "Clear these stretches.", "actions": acts, "closing": "Biogas."}}
    if region.language:
        out[region.language.code] = {"summary": "हे भाग साफ करा.", "actions": copy.deepcopy(acts),
                                     "closing": "बायोगॅस."}
    return out


def test_valid_reply_passes_english_only_region(facts, template):
    r.validate(reply(facts, template), facts, template)


@pytest.mark.parametrize("breakage, reason", [
    (lambda o: o.pop("en"), "missing"),
    (lambda o: o["en"].update(summary=" "), "empty summary"),
    (lambda o: o["en"]["actions"].pop(), "exactly 2 actions"),
    (lambda o: o["en"]["actions"][0].update(stretch="RV-77 Nowhere"), "unknown stretch"),
    (lambda o: o["en"]["actions"][0].update(stretch="Somewhere"), "unknown stretch"),
    (lambda o: o["en"]["actions"][0].update(tonnes=99999), "tonnes"),
    (lambda o: o["en"]["actions"][0].update(reason=""), "missing a field"),
    (lambda o: o["en"].update(closing="Done \U0001F600"), "emoji"),
    (lambda o: o["en"]["actions"][0].update(body="Someone else"), "bodies"),
])
def test_broken_replies_are_rejected(facts, template, breakage, reason):
    out = reply(facts, template)
    breakage(out)
    with pytest.raises(ValueError, match=reason):
        r.validate(out, facts, template)


def test_second_language_must_be_in_its_script(pune):
    briefs = json.loads((ROOT / "outputs" / "briefs.json").read_text(encoding="utf-8"))
    facts = briefs["facts"]
    out = {"en": briefs["en"], "mr": briefs["mr"]}
    r.validate(out, facts, pune)
    out["mr"] = dict(out["mr"], summary="Written in English by mistake.")
    with pytest.raises(ValueError, match="Devanagari"):
        r.validate(out, facts, pune)


def test_pune_prompt_is_unchanged(pune):
    assert r.system_prompt(pune) == (
        "You write weekly dispatch notes for municipal river-cleaning crews in Pune. Use only "
        "the numbers given. Plain and specific, no hype, no emoji, no markdown. For each body "
        "(PMC, PCMC, Khadki Cantonment Board) say which stretch to clear first, by when, the "
        "expected tonnes, and why (forecast or upstream source). End with one line on sending "
        "the biomass to biogas or compost.")
    text = r.schema_text(pune)
    assert '"body": "PMC | PCMC | Khadki Cantonment Board"' in text
    assert "written in Marathi (Devanagari)" in text and "like MM-27" in text
    assert "three actions in total, in the order PMC, PCMC, Khadki Cantonment Board" in text


def test_english_only_prompt_has_no_second_language(template, facts):
    text = r.schema_text(template)
    assert '"mr"' not in text and "two actions in total" in text
    assert r.languages(template) == ["en"]
    p = r.prompt(facts, template)
    assert p.startswith("Facts (JSON):") and json.dumps(facts["pass_date"]) in p
