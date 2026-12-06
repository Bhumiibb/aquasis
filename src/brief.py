"""M7: Gemini dispatch brief in English and Marathi, built only from cached facts.

Facts for the latest clear pass: the top 5 stretches by forecast coverage, plus any stretch
forecast to cross the action line and the top stretch for each body (so PMC, PCMC and
Khadki Cantonment Board each get an action), with current and forecast coverage, the
forecast date, estimated wet tonnes and biogas (from the assumptions in config.py), and
the attribution result. Gemini returns strict JSON; it is validated and retried once.
Output: outputs/briefs.json with generated_at, model and the facts used.
The app calls this script only from its Regenerate button.
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import geopandas as gpd  # noqa: E402
import pandas as pd  # noqa: E402

import config  # noqa: E402

BODY_NAMES = {"PMC": "PMC", "PCMC": "PCMC", "Khadki Cantonment": "Khadki Cantonment Board"}
BODIES = list(BODY_NAMES.values())

SYSTEM = (
    "You write weekly dispatch notes for municipal river-cleaning crews in Pune. Use only the "
    "numbers given. Plain and specific, no hype, no emoji, no markdown. For each body (PMC, "
    "PCMC, Khadki Cantonment Board) say which stretch to clear first, by when, the expected "
    "tonnes, and why (forecast or upstream source). End with one line on sending the biomass "
    "to biogas or compost."
)

SCHEMA_TEXT = """Return only this JSON object, nothing else:
{
  "en": {
    "summary": "two or three sentences for all three bodies",
    "actions": [
      {"body": "PMC | PCMC | Khadki Cantonment Board", "stretch": "stretch_id and place",
       "by": "a date from the facts, like 18 Dec 2026", "tonnes": <number from est_wet_tonnes>,
       "reason": "one sentence: forecast or upstream link, with its numbers"}
    ],
    "closing": "one line on sending the biomass to biogas or compost"
  },
  "mr": {same keys and the same actions in the same order, written in Marathi (Devanagari);
         keep stretch ids like MM-27 and numbers in Western digits}
}
Exactly one action per body, three actions in total, in the order PMC, PCMC,
Khadki Cantonment Board. tonnes must be the est_wet_tonnes of the chosen stretch.
For each body pick its stretch forecast to cross the action line if it has one, otherwise
its stretch with the highest forecast_pct. Base the reason on the stretch's status, current
and forecast coverage (for example "71% covered now, still 44% by 18 Dec 2026, above the
40% action line"); never present falling coverage as the reason to clear. Mention the
upstream link only as "moves with <stretch> on the same pass (r = <r>)"; never write
"lag", and never claim a lead time."""


def fmt_date(d):
    d = pd.Timestamp(d)
    return f"{d.day} {d:%b %Y}"


def build_facts():
    fc = pd.read_csv(config.FORECAST_CSV, parse_dates=["base_date", "forecast_date"])
    fc = fc[fc["base_date"] == fc["base_date"].max()]
    st = gpd.read_file(config.STRETCHES_GEOJSON)[["stretch_id", "place", "jurisdiction",
                                                  "area_m2", "order"]]
    m = fc.merge(st, on="stretch_id").sort_values("pct_forecast", ascending=False)

    picked = pd.concat([
        m.head(5),
        m[m["crosses_action_line"].astype(bool)],
        m.groupby("jurisdiction").head(1),
    ]).drop_duplicates("stretch_id").sort_values("order")

    stretches = []
    for r in picked.itertuples():
        tonnes = r.pct_forecast * r.area_m2 * config.WET_KG_PER_M2 / 1000
        stretches.append({
            "stretch_id": r.stretch_id,
            "place": r.place,
            "body": BODY_NAMES[r.jurisdiction],
            "current_pct": round(r.pct_current * 100),
            "forecast_pct": round(r.pct_forecast * 100),
            "forecast_date": fmt_date(r.forecast_date),
            "crosses_action_line": bool(r.crosses_action_line),
            "status": ("forecast to cross the action line" if r.crosses_action_line else
                       "past the action line now and still forecast above it"
                       if r.pct_current >= config.ACTION_LINE and
                       r.pct_forecast >= config.ACTION_LINE else
                       "past the action line now" if r.pct_current >= config.ACTION_LINE
                       else "below the action line"),
            "est_wet_tonnes": int(round(tonnes)),
            "est_biogas_m3": int(round(tonnes * config.BIOGAS_M3_PER_T, -1)),
            "is_mundhwa": r.stretch_id in ("MM-27", "MM-28"),
        })

    att = pd.read_csv(config.ATTRIBUTION_CSV)
    top = att.iloc[0]
    same_pass = bool((att["best_lag_days"] == 0).all())
    links = []
    for juris, body in BODY_NAMES.items():
        b = att[att["jurisdiction"] == juris]
        if len(b):
            o = b.iloc[0]
            links.append({"body": body, "stretch_id": o["stretch_id"], "place": o["place"],
                          "r": round(float(o["r"]), 2), "lag_days": int(o["best_lag_days"])})
    attribution = {
        "target": "Mundhwa (mean of MM-27 and MM-28)",
        "strongest_link": {"stretch_id": top["stretch_id"], "place": top["place"],
                           "body": BODY_NAMES[top["jurisdiction"]], "r": round(float(top["r"]), 2),
                           "lag_days": int(top["best_lag_days"])},
        "strongest_link_per_body": links,
        "note": ("Coverage at these stretches rises and falls with Mundhwa on the same pass; no "
                 "stretch shows a measurable lead at 5-day steps. Association, not proof."
                 if same_pass else
                 "lag_days is how many days the upstream stretch leads Mundhwa. "
                 "Association, not proof."),
    }

    base = fc["base_date"].iloc[0]
    week_of = base + pd.Timedelta(days=(7 - base.weekday()) % 7)  # next Monday
    return {
        "pass_date": fmt_date(base),
        "week_of": fmt_date(week_of),
        "forecast_date": fmt_date(fc["forecast_date"].iloc[0]),
        "action_line_pct": round(config.ACTION_LINE * 100),
        "stretches": stretches,
        "attribution": attribution,
        "assumptions": {
            "wet_kg_per_m2": config.WET_KG_PER_M2,
            "biogas_m3_per_wet_tonne": config.BIOGAS_M3_PER_T,
            "tonnes_basis": "forecast coverage x stretch area x wet_kg_per_m2",
        },
    }


EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿]")


def _num(v):
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"\d+(?:\.\d+)?", str(v).replace(",", ""))
    return float(m.group()) if m else None


def validate(out, facts):
    """Raise ValueError with a short reason if the reply breaks the contract."""
    if not isinstance(out, dict) or set(out) < {"en", "mr"}:
        raise ValueError("missing en or mr")
    ids = {s["stretch_id"] for s in facts["stretches"]}
    tonnes_ok = {s["est_wet_tonnes"] for s in facts["stretches"]}
    for lang in ("en", "mr"):
        part = out[lang]
        if not isinstance(part, dict) or not str(part.get("summary", "")).strip():
            raise ValueError(f"{lang}: empty summary")
        acts = part.get("actions")
        if not isinstance(acts, list) or len(acts) != 3:
            raise ValueError(f"{lang}: need exactly 3 actions")
        for a in acts:
            if not all(str(a.get(k, "")).strip() for k in ("body", "stretch", "by", "reason")):
                raise ValueError(f"{lang}: action missing a field")
            sid = re.search(r"MM-\d{2}", str(a["stretch"]))
            if not sid or sid.group() not in ids:
                raise ValueError(f"{lang}: unknown stretch {a['stretch']!r}")
            t = _num(a.get("tonnes"))
            if t is None or int(round(t)) not in tonnes_ok:
                raise ValueError(f"{lang}: tonnes {a.get('tonnes')!r} not in the facts")
        if EMOJI.search(json.dumps(part, ensure_ascii=False)):
            raise ValueError(f"{lang}: contains emoji")
    bodies = [a["body"] for a in out["en"]["actions"]]
    if sorted(bodies) != sorted(BODIES):
        raise ValueError(f"en: bodies {bodies} are not exactly {BODIES}")
    if not re.search("[ऀ-ॿ]", out["mr"]["summary"]):
        raise ValueError("mr: summary is not in Devanagari")


TIMEOUT_MS = 90_000  # per request; Gemini sometimes stalls under load
TRANSIENT = {429, 500, 502, 503, 504}


USED_MODEL = {"name": None}


def _generate(client, types, text):
    """One generate call. On overload or timeout: one retry, then the next fallback model."""
    import time

    from google.genai import errors

    models = [config.GEMINI_MODEL] + [m for m in config.GEMINI_FALLBACK_MODELS
                                      if m != config.GEMINI_MODEL]
    last = None
    for model_name in models:
        for i in range(2):
            try:
                reply = client.models.generate_content(
                    model=model_name,
                    contents=text,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM,
                        response_mime_type="application/json",
                        temperature=0.3,
                    ),
                )
                USED_MODEL["name"] = model_name
                return reply
            except errors.APIError as e:
                code, status = getattr(e, "code", None), getattr(e, "status", "")
                last = f"{code} {status}"
                if code == 404:  # model retired or not enabled for this key: try the next
                    print(f"{model_name} not available ({last})")
                    break
                if code not in TRANSIENT:
                    raise RuntimeError(f"Gemini error {last} from {model_name}") from None
                print(f"{model_name} busy ({last})" + (", retrying in 10 s" if i == 0 else ""))
                if i == 0:
                    time.sleep(10)
    raise RuntimeError(f"Gemini busy on every model ({last}); try Regenerate later")


def ask_gemini(facts):
    from google import genai
    from google.genai import types

    if not config.GEMINI_API_KEY or not config.GEMINI_MODEL:
        raise RuntimeError("GEMINI_API_KEY or GEMINI_MODEL is not set in .env")
    client = genai.Client(api_key=config.GEMINI_API_KEY,
                          http_options=types.HttpOptions(timeout=TIMEOUT_MS))
    prompt = ("Facts (JSON):\n" + json.dumps(facts, indent=2, ensure_ascii=False) +
              "\n\n" + SCHEMA_TEXT)
    last_err = None
    for attempt in (1, 2):
        text = prompt if attempt == 1 else (
            prompt + f"\n\nYour previous reply was rejected: {last_err}. Fix that.")
        reply = _generate(client, types, text)
        try:
            out = json.loads(reply.text or "")
            validate(out, facts)
            return out
        except (ValueError, json.JSONDecodeError) as e:
            last_err = str(e)[:200]
            print(f"Attempt {attempt} rejected: {last_err}")
    raise RuntimeError(f"Gemini reply failed validation twice: {last_err}")


def main():
    facts = build_facts()
    print(f"Facts: pass {facts['pass_date']}, {len(facts['stretches'])} stretches: "
          + ", ".join(f"{s['stretch_id']} ({s['body']})" for s in facts["stretches"]))
    out = ask_gemini(facts)
    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "model": USED_MODEL["name"],
        "facts": facts,
        "en": out["en"],
        "mr": out["mr"],
    }
    config.BRIEFS_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False),
                                  encoding="utf-8")
    print(f"Saved {config.BRIEFS_JSON.relative_to(config.ROOT)}")
    for a in out["en"]["actions"]:
        print(f"  {a['body']}: {a['stretch']}, by {a['by']}, about {a['tonnes']} t. {a['reason']}")


if __name__ == "__main__":
    main()
