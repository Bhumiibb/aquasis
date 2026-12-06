"""Forecast tab: two weeks ahead from the latest clear pass, the model and the assumptions."""

import streamlit as st

from ui import components as c
from ui import text
from aquasis.brief_rules import fmt_date


def render(page):
    if page.fc_latest is None:
        c.render(c.empty_state("Run src/analysis.py to forecast coverage two weeks ahead."))
        return
    c.render(c.panel_heading(f"Expected by {fmt_date(page.fc_target)}",
                             c.chip(f"from {fmt_date(page.fc_base)}", "neutral")))
    c.render(c.sentence(text.forecast_sentence(page)))
    if not page.on_fc_pass:
        c.render(c.caveat(f"The forecast runs from the latest clear pass, "
                          f"{fmt_date(page.fc_base)}. Pick that pass to see it on the "
                          "ribbon."))
    c.render(c.ranked_list(text.forecast_rows(page)))

    with st.expander("Model"):
        c.render(c.key_values(text.model_pairs(page.metrics, page.fc_meta)))
        c.render(c.caveat(text.MODEL_LIMITS))
    with st.expander("Assumptions"):
        c.render(c.key_values(text.assumption_pairs(page)))
