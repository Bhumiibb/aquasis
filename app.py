from datetime import date

import pandas as pd
import streamlit as st
from streamlit.components.v1 import html as st_html
from streamlit_folium import st_folium

from ui import charts
from ui import components as c
from ui import data
from ui.map import build_map, nearest_stretch
from ui.theme import inject_css

DASH = "—"
PAGE_ICON = str(c.FAVICON_PNG) if c.FAVICON_PNG.exists() else None
st.set_page_config(
    layout="wide",
    page_title="AquaSis | Mula-Mutha river observatory",
    page_icon=PAGE_ICON,
    initial_sidebar_state="collapsed",
)
inject_css()

cfg = data.config
stretches = data.stretches()
lines = data.centrelines()
cov, is_sample = data.coverage()
fc = data.forecast()
att = data.attribution()
metrics = data.model_metrics() or {}

SOURCES = [
    "Sentinel-2 surface reflectance, Copernicus, via Google Earth Engine",
    "River channel from OpenStreetMap",
    "Daily temperature from the Open-Meteo archive",
]
METHOD = ("A Random Forest trained on 90 hand-labelled pixels classifies floating vegetation "
          "per 10 m pixel; coverage is summed per 1 km stretch on each clear pass. An XGBoost "
          "model forecasts each stretch two weeks ahead.")


def footer():
    c.render(c.footer(SOURCES, METHOD, data.fmt_date(date.today())))


def tonnes_wet(m2):
    return m2 * cfg.WET_KG_PER_M2 / 1000


if stretches is None or lines is None or cov is None:
    c.render(c.masthead(DASH))
    missing = "src/channel.py" if stretches is None else "src/coverage.py or src/make_mock.py"
    c.render(c.empty_state(f"No data yet. Run {missing}, then reload this page."))
    footer()
    st.stop()

# Masthead: brand on the left, clear-pass selector on the right
dates = sorted(cov["date"].unique(), reverse=True)
brand, picker = st.columns([9, 3], vertical_alignment="center")
with brand:
    c.render(c.masthead(None, sample=is_sample))
with picker:
    sel_date = st.selectbox(
        "Clear pass", dates, format_func=data.fmt_date, key="sel_date",
        label_visibility="collapsed",
    )
sel_date = pd.Timestamp(sel_date)

day = cov[cov["date"] == sel_date].merge(
    stretches[["stretch_id", "place", "jurisdiction", "area_m2", "order"]], on="stretch_id"
)
pct_by_id = dict(zip(day["stretch_id"], day["pct"]))
area_by_id = dict(zip(stretches["stretch_id"], stretches["area_m2"]))
names = dict(zip(stretches["stretch_id"], stretches["place"]))

# Forecast: always made from the latest clear pass; shown on the page only for that pass
fc_latest, fc_base, fc_target = None, None, None
if fc is not None and len(fc):
    fc_base = fc["base_date"].max()
    fc_latest = fc[fc["base_date"] == fc_base].copy()
    fc_target = fc_latest["forecast_date"].iloc[0]
on_fc_pass = fc_latest is not None and sel_date == fc_base
fc_meta = metrics.get("forecast", {})
mae = fc_meta.get("mae_xgb_pts", 0) / 100 or None

# Selected stretch: highest coverage on the selected pass unless the user picked one
if st.session_state.get("sel_for_date") != sel_date or "sel_id" not in st.session_state:
    st.session_state["sel_id"] = day.loc[day["pct"].idxmax(), "stretch_id"] if len(day) else stretches["stretch_id"].iloc[0]
    st.session_state["sel_for_date"] = sel_date

# Headline
measured_area = (day["area_m2"] * day["valid_pixel_frac"]).sum()
covered = day["floating_m2"].sum() / measured_area if measured_area else 0.0
n_past = int((day["pct"] >= cfg.ACTION_LINE).sum())
n_meas = len(day)
action_pct = f"{cfg.ACTION_LINE:.0%}"

line1 = (f"On {data.fmt_date(sel_date)}, floating vegetation covered "
         f"{c.num(f'{covered:.0%}')} of the measured channel.")
if on_fc_pass:
    n_cross = int(fc_latest["crosses_action_line"].sum())
    verb = "stretch is" if n_cross == 1 else "stretches are"
    line1 += (f" {c.num(n_cross)} {verb} forecast to cross the {action_pct} action line "
              "within two weeks.")
c.render(c.headline(line1))

# Figures
if on_fc_pass:
    exp = f"{fc_latest['pct_forecast'].mean():.0%}"
    exp_note = (f"mean stretch coverage by {data.fmt_date(fc_target)}, "
                f"from {fc_latest['pct_current'].mean():.0%} now")
elif fc_latest is not None:
    exp, exp_note = DASH, f"forecast runs from the latest pass, {data.fmt_date(fc_base)}"
else:
    exp, exp_note = DASH, "after src/analysis.py runs"
tonnes = tonnes_wet(day["floating_m2"].sum())
c.render(c.figure_row([
    ("Channel covered", f"{covered:.0%}", "", "of measured channel"),
    ("Stretches past the action line", f"{n_past}", f"of {n_meas}", f"at {action_pct} or more"),
    ("Expected in 14 days", exp, "", exp_note),
    ("Recoverable biomass", f"{tonnes:,.0f}", "t",
     f"wet, assumption {cfg.WET_KG_PER_M2:g} kg/m²"),
]))

# Main: map 7/12, panel 5/12
left, right = st.columns([7, 5])
with left:
    m = build_map(lines, pct_by_id, st.session_state["sel_id"])
    out = st_folium(m, height=560, use_container_width=True, key="map",
                    returned_objects=["last_object_clicked"])
    click = (out or {}).get("last_object_clicked")
    if click and click != st.session_state.get("last_click"):
        st.session_state["last_click"] = click
        new_id = nearest_stretch(lines, click["lat"], click["lng"])
        if new_id != st.session_state["sel_id"]:
            st.session_state["sel_id"] = new_id
            st.rerun()

with right:
    t_stretch, t_sources, t_forecast, t_dispatch = st.tabs(
        ["Stretch", "Sources", "Forecast", "Dispatch"]
    )
    sel = stretches[stretches["stretch_id"] == st.session_state["sel_id"]].iloc[0]
    sid = sel["stretch_id"]

    # Stretch: one stretch, every clear pass, plus its forecast
    with t_stretch:
        c.render(c.panel_heading(f"{sid}, {sel['place']}", c.chip(sel["jurisdiction"], "neutral")))
        row = day[day["stretch_id"] == sid]
        if len(row):
            r = row.iloc[0]
            ha = r["floating_m2"] / 10_000
            t = tonnes_wet(r["floating_m2"])
            c.render(c.sentence(
                f"{c.num(f'{r.pct:.0%}')} covered on {data.fmt_date(sel_date)}, about "
                f"{c.num(f'{ha:.1f}')} ha of floating mat: about {c.num(f'{t:,.0f}')} t wet, "
                f"about {c.num(f'{t * cfg.BIOGAS_M3_PER_T:,.0f}')} m³ of biogas (assumptions)."
            ))
        else:
            c.render(c.empty_state("No clear view of this stretch on this pass. Pick another date."))
        fc_row = None
        if fc_latest is not None:
            hit = fc_latest[fc_latest["stretch_id"] == sid]
            fc_row = hit.iloc[0].to_dict() if len(hit) else None
        fig = charts.stretch_chart(cov[cov["stretch_id"] == sid], cfg.ACTION_LINE, sel_date,
                                   forecast=fc_row, mae=mae)
        st.plotly_chart(fig, width="stretch", config=charts.fig_config(), theme=None)
        note = "Dots are clear passes, joined across gaps of 15 days or less."
        if fc_row is not None:
            note += (f" Dashed line: forecast to {data.fmt_date(fc_target)}, "
                     f"band of plus or minus {fc_meta.get('mae_xgb_pts', 0):.0f} points (test error).")
        note += " Double-click the chart for all years since 2019."
        c.render(c.caveat(note))

    # Sources: which upstream stretches move with Mundhwa
    with t_sources:
        if att is None or att.empty:
            c.render(c.empty_state("Run src/analysis.py to rank the upstream stretches that lead Mundhwa."))
        else:
            all_same_pass = bool((att["best_lag_days"] == 0).all())
            heading = ("Upstream stretches that move with Mundhwa" if all_same_pass
                       else "Upstream stretches that lead Mundhwa")
            c.render(c.panel_heading(heading))
            c.render(c.caveat("Association, not proof. Use it to coordinate clearing, "
                              "not to assign blame."))
            top = att.iloc[0]
            lead = ("on the same pass" if top["best_lag_days"] == 0
                    else f"by about {top['best_lag_days']} days")
            text = (f"Mundhwa (MM-27 and MM-28) rises and falls with {top['stretch_id']} "
                    f"{top['place']} ({top['jurisdiction']}) {lead}, r = {c.num(f'{top.r:.2f}')}.")
            others = []
            for body in ("Khadki Cantonment", "PCMC"):
                b = att[att["jurisdiction"] == body]
                if len(b) and body != top["jurisdiction"]:
                    o = b.iloc[0]
                    others.append(f"{o['stretch_id']} {o['place']} ({body}, r = {o['r']:.2f})")
            if others:
                text += " Outside PMC the strongest links are " + " and ".join(others) + "."
            if all_same_pass:
                text += (" No stretch shows a lead at 5-day steps, so mats seem to build along "
                         "the whole river together: a case for clearing in step, not in turn.")
            c.render(c.sentence(text))
            rows = []
            for a in att.head(8).itertuples():
                lag = "same pass" if a.best_lag_days == 0 else f"leads by {a.best_lag_days} days"
                rows.append(dict(title=f"{a.stretch_id} {a.place}",
                                 sub=f"{a.jurisdiction}, {lag}, n = {a.n}",
                                 value=f"r = {a.r:.2f}", bar=max(a.r, 0)))
            c.render(c.ranked_list(rows))
            c.render(c.caveat("Pearson r between each stretch and Mundhwa on 5-day steps within "
                              "each dry season since 2019, at lags of 0 to 30 days; the best lag "
                              "is shown. n is the number of paired steps."))

    # Forecast: two weeks ahead from the latest clear pass
    with t_forecast:
        if fc_latest is None:
            c.render(c.empty_state("Run src/analysis.py to forecast coverage two weeks ahead."))
        else:
            c.render(c.panel_heading(f"Expected by {data.fmt_date(fc_target)}",
                                     c.chip(f"from {data.fmt_date(fc_base)}", "neutral")))
            cross = fc_latest[fc_latest["crosses_action_line"].astype(bool)]
            lead_row = (cross.sort_values("pct_forecast", ascending=False).iloc[0] if len(cross)
                        else fc_latest.sort_values("pct_forecast", ascending=False).iloc[0])
            lid = lead_row["stretch_id"]
            t = tonnes_wet(lead_row["pct_forecast"] * area_by_id.get(lid, 0))
            verb = "cross the action line and reach" if len(cross) else "reach"
            c.render(c.sentence(
                f"In two weeks {lid} {names.get(lid, '')} is expected to {verb} "
                f"{c.num(f'{lead_row.pct_forecast:.0%}')}. Clear it now: about "
                f"{c.num(f'{t:,.0f}')} t wet, about {c.num(f'{t * cfg.BIOGAS_M3_PER_T:,.0f}')} m³ "
                "of biogas (assumptions)."
            ))
            if not on_fc_pass:
                c.render(c.caveat(f"The forecast runs from the latest clear pass, "
                                  f"{data.fmt_date(fc_base)}. Pick that pass to see it on the "
                                  "ribbon."))
            top = fc_latest.sort_values("pct_forecast", ascending=False).head(5)
            show = pd.concat([cross, top]).drop_duplicates("stretch_id")
            show = show.sort_values("pct_forecast", ascending=False)
            rows = []
            for f in show.itertuples():
                chip = (c.chip(f"Crosses {action_pct}", "bloom") if f.crosses_action_line
                        else "")
                rows.append(dict(title=f"{f.stretch_id} {names.get(f.stretch_id, '')}",
                                 sub=f"{f.pct_current:.0%} now",
                                 value=f"{f.pct_forecast:.0%}", bar=f.pct_forecast, chip=chip))
            c.render(c.ranked_list(rows))

            with st.expander("Model"):
                rf = metrics.get("rf", {})
                rule = metrics.get("ndvi_rule", {})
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
                c.render(c.key_values(pairs))
                c.render(c.caveat(
                    "Limits: the classifier learned from two dates, so coverage is approximate. "
                    "The forecast pulls very high stretches back toward the seasonal average; "
                    "read it as which stretches are rising, not an exact figure. Correlations "
                    "use 5-day steps, so a lead shorter than 5 days would not show."
                ))
            with st.expander("Assumptions"):
                c.render(c.key_values([
                    ("Wet biomass", f"{cfg.WET_KG_PER_M2:g} kg/m² (38 t/ha), assumption: the "
                                    "March value in Lahon et al. 2023, PeerJ 11:e14811; "
                                    "September mats reach 408 t/ha"),
                    ("Biogas", f"about {cfg.BIOGAS_M3_PER_T} m³ per wet tonne, assumption: "
                               "derived from Soeprijanto et al. 2021, IJRED 10(1):27-35 "
                               "(0.398 L per g volatile solids, 5.65% solids)"),
                    ("Action line", f"{action_pct} of a stretch covered, assumption chosen "
                                    "for this tool, not an official threshold"),
                    ("Mundhwa", "mean of MM-27 and MM-28"),
                ]))

    # Dispatch: cached Gemini brief; Gemini is called only from the Regenerate button
    with t_dispatch:
        brief = data.briefs()
        if brief is None:
            c.render(c.empty_state("Run src/brief.py, or press Regenerate, to draft the "
                                   "dispatch note in English and Marathi."))
        else:
            c.render(c.dispatch_note(brief))
            made = pd.Timestamp(brief.get("generated_at"))
            c.render(c.fine_print(
                f"Drafted by Gemini from the figures above on {data.fmt_date(made)}, "
                f"{made:%H:%M}. Check before sending."))
        if st.button("Regenerate", type="secondary", key="regen_brief"):
            import subprocess
            import sys

            with st.spinner("Drafting the brief with Gemini"):
                try:
                    res = subprocess.run(
                        [sys.executable, str(cfg.ROOT / "src" / "brief.py")],
                        cwd=str(cfg.ROOT), capture_output=True, text=True, timeout=480,
                        encoding="utf-8", errors="replace",
                        env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"},
                    )
                except subprocess.TimeoutExpired:
                    res = None
            if res is not None and res.returncode == 0:
                st.session_state.pop("brief_error", None)
                st.rerun()
            elif res is None:
                st.session_state["brief_error"] = "Gemini did not answer within 8 minutes."
            else:
                tail = (res.stderr or res.stdout).strip().splitlines()[-1:] or ["unknown error"]
                st.session_state["brief_error"] = tail[0][:300]
        if st.session_state.get("brief_error"):
            c.render(c.caveat("Regenerate failed, the note above is unchanged: "
                              + st.session_state["brief_error"]))

# Signature: the river ribbon
forecast_ids = set()
if on_fc_pass:
    forecast_ids = set(fc_latest.loc[fc_latest["crosses_action_line"].astype(bool), "stretch_id"])
c.render(c.panel_heading("The river, upstream to downstream"))
ribbon_note = "Each cell is about 1 km of channel. Colour shows floating vegetation on the selected pass."
if forecast_ids:
    ribbon_note += f" A bloom bar marks a stretch forecast to cross {action_pct} within two weeks."
c.render(c.sentence(ribbon_note))
st_html(c.river_ribbon(stretches, pct_by_id, st.session_state["sel_id"], forecast_ids,
                       data.fmt_date(sel_date)), height=112)

ids = stretches["stretch_id"].tolist()


def _pick():
    st.session_state["sel_id"] = st.session_state["stretch_pick"]


st.session_state["stretch_pick"] = st.session_state["sel_id"]
pick_col, _ = st.columns([3, 9])
with pick_col:
    st.selectbox("Stretch", ids, key="stretch_pick", format_func=lambda s: f"{s} {names[s]}",
                 on_change=_pick)

footer()
