"""M7: Gemini dispatch brief in English and the region's language, built only from cached facts.

Facts for the latest clear pass: the top 5 stretches by forecast coverage, plus any stretch
forecast to cross the action line and the top stretch for each body (so every civic body
in the region profile gets an action), with current and forecast coverage, the forecast
date, estimated wet tonnes and biogas (from the assumptions in config.py), and the
attribution result. Gemini returns strict JSON; it is validated and retried once.
Output: outputs/briefs.json with generated_at, model and the facts used.
The app calls this script only from its Regenerate button.

The facts, prompt text and validation rules live in src/aquasis/brief_rules.py; this
script only reads files and calls Gemini.
"""

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import geopandas as gpd  # noqa: E402
import pandas as pd  # noqa: E402

import config  # noqa: E402
from aquasis import brief_rules as rules  # noqa: E402

REGION = config.REGION
TIMEOUT_MS = 90_000  # per request; Gemini sometimes stalls under load
TRANSIENT = {429, 500, 502, 503, 504}
USED_MODEL = {"name": None}


def build_facts():
    fc = pd.read_csv(config.FORECAST_CSV, parse_dates=["base_date", "forecast_date"])
    st = gpd.read_file(config.STRETCHES_GEOJSON)
    att = pd.read_csv(config.ATTRIBUTION_CSV)
    return rules.build_facts(fc, st, att, REGION, config.ACTION_LINE, config.WET_KG_PER_M2,
                             config.BIOGAS_M3_PER_T)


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
                        system_instruction=rules.system_prompt(REGION),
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
    prompt = rules.prompt(facts, REGION)
    last_err = None
    for attempt in (1, 2):
        text = prompt if attempt == 1 else (
            prompt + f"\n\nYour previous reply was rejected: {last_err}. Fix that.")
        reply = _generate(client, types, text)
        try:
            out = json.loads(reply.text or "")
            rules.validate(out, facts, REGION)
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
        **{code: out[code] for code in rules.languages(REGION)},
    }
    config.BRIEFS_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False),
                                  encoding="utf-8")
    print(f"Saved {config.BRIEFS_JSON.relative_to(config.ROOT)}")
    for a in out["en"]["actions"]:
        print(f"  {a['body']}: {a['stretch']}, by {a['by']}, about {a['tonnes']} t. {a['reason']}")


if __name__ == "__main__":
    main()
