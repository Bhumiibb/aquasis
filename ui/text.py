"""Every sentence, figure and list row the page prints, built from a Page. No Streamlit
calls, so each one can be tested on its own. Region names come from the profile."""

import pandas as pd

import ui  # noqa: F401  (puts src/ on the import path)
from aquasis.brief_rules import bodies, fmt_date
from ui.components import chip, num

DASH = "—"
SOURCES = [
    "Sentinel-2 surface reflectance, Copernicus, via Google Earth Engine",
    "River channel from OpenStreetMap",
    "Daily temperature from the Open-Meteo archive",
]


def page_title(region):
    return f"AquaSis | {region.river} river observatory"


def method(metrics):
    rf = (metrics or {}).get("rf") or {}
    if rf:
        n = rf.get("n_train", 0) + rf.get("n_test", 0)
        classifier = (f"A Random Forest trained on {n} hand-labelled pixels classifies "
                      "floating vegetation per 10 m pixel")
    else:
        classifier = "An NDVI > 0.3 rule marks floating vegetation per 10 m pixel"
    return (f"{classifier}; coverage is summed per 1 km stretch on each clear pass. An XGBoost "
            "model forecasts each stretch two weeks ahead.")


def missing_data(stretches_missing):
    step = "src/channel.py" if stretches_missing else "src/coverage.py or src/make_mock.py"
    return f"No data yet. Run {step}, then reload this page."


# Headline and figures
def headline(p):
    text = (f"On {fmt_date(p.sel_date)}, floating vegetation covered "
            f"{num(f'{p.covered:.0%}')} of the measured channel.")
    if p.on_fc_pass:
        n_cross = int(p.fc_latest["crosses_action_line"].sum())
        verb = "stretch is" if n_cross == 1 else "stretches are"
        text += (f" {num(n_cross)} {verb} forecast to cross the {p.action_pct} action line "
                 "within two weeks.")
    return text


def figures(p):
    if p.on_fc_pass:
        exp = f"{p.fc_latest['pct_forecast'].mean():.0%}"
        exp_note = (f"mean stretch coverage by {fmt_date(p.fc_target)}, "
                    f"from {p.fc_latest['pct_current'].mean():.0%} now")
    elif p.fc_latest is not None:
        exp, exp_note = DASH, f"forecast runs from the latest pass, {fmt_date(p.fc_base)}"
    else:
        exp, exp_note = DASH, "after src/analysis.py runs"
    tonnes = p.tonnes(p.day["floating_m2"].sum())
    return [
        ("Channel covered", f"{p.covered:.0%}", "", "of measured channel"),
        ("Stretches past the action line", f"{p.n_past}", f"of {p.n_measured}",
         f"at {p.action_pct} or more"),
        ("Expected in 14 days", exp, "", exp_note),
        ("Recoverable biomass", f"{tonnes:,.0f}", "t",
         f"wet, assumption {p.cfg.WET_KG_PER_M2:g} kg/m²"),
    ]


# Stretch tab
def stretch_sentence(p, row):
    ha = row["floating_m2"] / 10_000
    t = p.tonnes(row["floating_m2"])
    return (f"{num(f'{row.pct:.0%}')} covered on {fmt_date(p.sel_date)}, about "
            f"{num(f'{ha:.1f}')} ha of floating mat: about {num(f'{t:,.0f}')} t wet, "
            f"about {num(f'{p.biogas(t):,.0f}')} m³ of biogas (assumptions).")


def chart_note(p, has_forecast):
    note = "Dots are clear passes, joined across gaps of 15 days or less."
    if has_forecast:
        note += (f" Dashed line: forecast to {fmt_date(p.fc_target)}, "
                 f"band of plus or minus {p.fc_meta.get('mae_xgb_pts', 0):.0f} points (test error).")
    note += f" Double-click the chart for all years since {p.region.first_year}."
    return note


# Sources tab
def sources_empty(p):
    return f"Run src/analysis.py to rank the upstream stretches that lead {p.region.hotspot_name}."


def all_same_pass(att):
    return bool((att["best_lag_days"] == 0).all())


def sources_heading(p):
    verb = "move with" if all_same_pass(p.att) else "lead"
    return f"Upstream stretches that {verb} {p.region.hotspot_name}"


def sources_summary(p):
    att, region = p.att, p.region
    top = att.iloc[0]
    lead = ("on the same pass" if top["best_lag_days"] == 0
            else f"by about {top['best_lag_days']} days")
    text = (f"{region.hotspot_name} ({region.hotspot_label}) rises and falls with "
            f"{top['stretch_id']} {top['place']} ({top['jurisdiction']}) {lead}, "
            f"r = {num(f'{top.r:.2f}')}.")
    others = []
    home = p.hotspot_body
    for body in [j.name for j in reversed(region.jurisdictions) if j.name != home]:
        b = att[att["jurisdiction"] == body]
        if len(b) and body != top["jurisdiction"]:
            o = b.iloc[0]
            others.append(f"{o['stretch_id']} {o['place']} ({body}, r = {o['r']:.2f})")
    if others:
        text += f" Outside {home} the strongest links are " + " and ".join(others) + "."
    if all_same_pass(att):
        text += (" No stretch shows a lead at 5-day steps, so mats seem to build along "
                 "the whole river together: a case for clearing in step, not in turn.")
    return text


def sources_rows(att, n=8):
    rows = []
    for a in att.head(n).itertuples():
        lag = "same pass" if a.best_lag_days == 0 else f"leads by {a.best_lag_days} days"
        rows.append(dict(title=f"{a.stretch_id} {a.place}",
                         sub=f"{a.jurisdiction}, {lag}, n = {a.n}",
                         value=f"r = {a.r:.2f}", bar=max(a.r, 0)))
    return rows


def sources_method(p):
    return (f"Pearson r between each stretch and {p.region.hotspot_name} on 5-day steps within "
            f"each dry season since {p.region.first_year}, at lags of 0 to 30 days; the best lag "
            "is shown. n is the number of paired steps.")


# Forecast tab
def forecast_lead(p):
    """The stretch to clear first: forecast to cross the line, else the highest forecast."""
    f = p.fc_latest
    cross = f[f["crosses_action_line"].astype(bool)]
    pool = cross if len(cross) else f
    return pool.sort_values("pct_forecast", ascending=False).iloc[0], len(cross) > 0


def forecast_sentence(p):
    lead_row, crosses = forecast_lead(p)
    lid = lead_row["stretch_id"]
    t = p.tonnes(lead_row["pct_forecast"] * p.area_by_id.get(lid, 0))
    verb = "cross the action line and reach" if crosses else "reach"
    return (f"In two weeks {lid} {p.names.get(lid, '')} is expected to {verb} "
            f"{num(f'{lead_row.pct_forecast:.0%}')}. Clear it now: about "
            f"{num(f'{t:,.0f}')} t wet, about {num(f'{p.biogas(t):,.0f}')} m³ "
            "of biogas (assumptions).")


def forecast_rows(p, top_n=5):
    f = p.fc_latest
    cross = f[f["crosses_action_line"].astype(bool)]
    top = f.sort_values("pct_forecast", ascending=False).head(top_n)
    show = pd.concat([cross, top]).drop_duplicates("stretch_id")
    show = show.sort_values("pct_forecast", ascending=False)
    rows = []
    for r in show.itertuples():
        mark = chip(f"Crosses {p.action_pct}", "bloom") if r.crosses_action_line else ""
        rows.append(dict(title=f"{r.stretch_id} {p.names.get(r.stretch_id, '')}",
                         sub=f"{r.pct_current:.0%} now",
                         value=f"{r.pct_forecast:.0%}", bar=r.pct_forecast, chip=mark))
    return rows


def model_pairs(metrics, fc_meta):
    rf = metrics.get("rf") or {}
    rule = metrics.get("ndvi_rule") or {}
    f1 = rf.get("f1", {})
    pairs = []
    if rf:
        pairs += [
            ("Classifier", f"Random Forest, {rf.get('trees', 100)} trees, "
                           f"{rf.get('n_train', 0) + rf.get('n_test', 0)} hand labels"),
            ("Accuracy", f"{rf.get('accuracy', 0):.0%} on {rf.get('n_test', 0)} "
                         "held-out points (3 classes)"),
            ("F1", f"water {f1.get('water', 0):.2f}, hyacinth "
                   f"{f1.get('hyacinth', 0):.2f}, other {f1.get('other', 0):.2f}"),
            ("Vegetation vs not", f"RF {rf.get('binary_accuracy', 0):.0%}, NDVI > "
                                  f"{rule.get('threshold', 0.3)} rule "
                                  f"{rule.get('accuracy', 0):.0%}"),
        ]
    if fc_meta:
        pairs += [
            ("Forecast", fc_meta.get("model", "")),
            ("Target", fc_meta.get("target", "")),
            ("Error", f"MAE {fc_meta.get('mae_xgb_pts', 0):.1f} points vs "
                      f"{fc_meta.get('mae_persistence_pts', 0):.1f} for "
                      "no change (persistence)"),
            ("Train", fc_meta.get("train", "")),
            ("Test", fc_meta.get("test", "")),
        ]
    return pairs


MODEL_LIMITS = (
    "Limits: the classifier learned from two dates, so coverage is approximate. "
    "The forecast pulls very high stretches back toward the seasonal average; "
    "read it as which stretches are rising, not an exact figure. Correlations "
    "use 5-day steps, so a lead shorter than 5 days would not show."
)


def assumption_pairs(p):
    cfg, region = p.cfg, p.region
    return [
        ("Wet biomass", f"{cfg.WET_KG_PER_M2:g} kg/m² (38 t/ha), assumption: the "
                        "March value in Lahon et al. 2023, PeerJ 11:e14811; "
                        "September mats reach 408 t/ha"),
        ("Biogas", f"about {cfg.BIOGAS_M3_PER_T} m³ per wet tonne, assumption: "
                   "derived from Soeprijanto et al. 2021, IJRED 10(1):27-35 "
                   "(0.398 L per g volatile solids, 5.65% solids)"),
        ("Action line", f"{p.action_pct} of a stretch covered, assumption chosen "
                        "for this tool, not an official threshold"),
        (region.hotspot_name, f"mean of {region.hotspot_label}"),
    ]


# Dispatch tab
def dispatch_empty(region):
    langs = "English" + (f" and {region.language.name}" if region.language else "")
    return f"Run src/brief.py, or press Regenerate, to draft the dispatch note in {langs}."


def dispatch_recipients(region):
    return bodies(region)


def drafted_by(made):
    return (f"Drafted by Gemini from the figures above on {fmt_date(made)}, "
            f"{made:%H:%M}. Check before sending.")


# Ribbon and the stretch table
def ribbon_note(p):
    note = ("Each cell is about 1 km of channel. Colour shows floating vegetation on the "
            "selected pass.")
    if p.crossing_ids:
        note += (f" A bloom bar marks a stretch forecast to cross {p.action_pct} within two "
                 "weeks.")
    return note


TABLE_HEADERS = ["Stretch", "Place", "Body", "Coverage", "Floating area", "Forecast"]
TABLE_NUMERIC = (3, 4, 5)


def table_caption(p):
    return (f"Coverage by stretch on {fmt_date(p.sel_date)}, upstream to downstream. "
            "The same numbers as the map and the ribbon.")


def table_rows(p):
    """One row per stretch, upstream to downstream, for the accessible table."""
    by_id = p.day.set_index("stretch_id") if len(p.day) else None
    rows = []
    for s in p.stretches.sort_values("order").itertuples():
        if by_id is not None and s.stretch_id in by_id.index:
            r = by_id.loc[s.stretch_id]
            cover = f"{r['pct']:.0%}"
            area = f"{r['floating_m2'] / 10_000:.1f} ha"
        else:
            cover, area = "no clear view", DASH
        fc = p.forecast_row(s.stretch_id) if p.on_fc_pass else None
        fcast = DASH if fc is None else f"{fc['pct_forecast']:.0%} by {fmt_date(p.fc_target)}"
        rows.append([s.stretch_id, s.place, s.jurisdiction, cover, area, fcast])
    return rows


KEYBOARD_NOTE = ("Keyboard and screen-reader users: pick a stretch with the Stretch selector "
                 "below instead of clicking the map; the table lists every stretch.")
