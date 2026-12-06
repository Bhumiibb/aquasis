"""Masthead: brand and tagline on the left, the clear-pass selector on the right."""

import pandas as pd
import streamlit as st

from ui import components as c
from ui import text
from ui.context import pass_dates
from aquasis.brief_rules import fmt_date


def render_empty(region):
    c.render(c.masthead(text.DASH, tagline=region.tagline))


def render(region, cov, is_sample):
    """Draw the masthead and return the selected pass date."""
    brand, picker = st.columns([9, 3], vertical_alignment="center")
    with brand:
        c.render(c.masthead(None, sample=is_sample, tagline=region.tagline))
    with picker:
        sel_date = st.selectbox(
            "Clear pass", pass_dates(cov), format_func=fmt_date, key="sel_date",
            label_visibility="collapsed",
        )
    return pd.Timestamp(sel_date)
