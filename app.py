"""AquaSis Streamlit app: reads data/processed and outputs only, never Earth Engine or Gemini
(except the explicit Regenerate button in the Dispatch tab).

The page is built from small parts in ui/:
  ui/data.py       cached, read-only loaders
  ui/context.py    the numbers for the selected pass (no Streamlit, tested)
  ui/text.py       every sentence the page prints (no Streamlit, tested)
  ui/sections/     one module per part of the page

The river and city come from the region profile (AQUASIS_REGION, default regions/pune.toml).
"""

import streamlit as st

from ui import components as c
from ui import data, text
from ui.context import build_page, default_stretch
from ui.sections import (dispatch_tab, footer, forecast_tab, map_panel, masthead, ribbon,
                         sources_tab, stretch_tab, summary)
from ui.theme import inject_css

cfg, region = data.config, data.region
st.set_page_config(
    layout="wide",
    page_title=text.page_title(region),
    page_icon=str(c.FAVICON_PNG) if c.FAVICON_PNG.exists() else None,
    initial_sidebar_state="collapsed",
)
inject_css()

stretches, lines = data.stretches(), data.centrelines()
cov, is_sample = data.coverage()
metrics = data.model_metrics() or {}

if stretches is None or lines is None or cov is None:
    masthead.render_empty(region)
    c.render(c.empty_state(text.missing_data(stretches is None)))
    footer.render(metrics)
    st.stop()

sel_date = masthead.render(region, cov, is_sample)
page = build_page(cfg, region, stretches, lines, cov, is_sample, sel_date,
                  fc=data.forecast(), att=data.attribution(), metrics=metrics)

# Selected stretch: highest coverage on the selected pass unless the user picked one
if st.session_state.get("sel_for_date") != sel_date or "sel_id" not in st.session_state:
    st.session_state["sel_id"] = default_stretch(page.day, stretches)
    st.session_state["sel_for_date"] = sel_date

summary.render(page)

# Main: map 7/12, panel 5/12
left, right = st.columns([7, 5])
with left:
    map_panel.render(page)
with right:
    t_stretch, t_sources, t_forecast, t_dispatch = st.tabs(
        ["Stretch", "Sources", "Forecast", "Dispatch"]
    )
    sel = stretches[stretches["stretch_id"] == st.session_state["sel_id"]].iloc[0]
    with t_stretch:
        stretch_tab.render(page, sel)
    with t_sources:
        sources_tab.render(page)
    with t_forecast:
        forecast_tab.render(page)
    with t_dispatch:
        dispatch_tab.render(page)

ribbon.render(page)
footer.render(metrics)
