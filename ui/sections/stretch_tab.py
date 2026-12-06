"""Stretch tab: one stretch on every clear pass, plus its forecast."""

import streamlit as st

from ui import charts
from ui import components as c
from ui import text


def render(page, sel):
    sid = sel["stretch_id"]
    c.render(c.panel_heading(f"{sid}, {sel['place']}", c.chip(sel["jurisdiction"], "neutral")))
    row = page.day[page.day["stretch_id"] == sid]
    if len(row):
        c.render(c.sentence(text.stretch_sentence(page, row.iloc[0])))
    else:
        c.render(c.empty_state("No clear view of this stretch on this pass. Pick another date."))
    fc_row = page.forecast_row(sid)
    fig = charts.stretch_chart(page.cov[page.cov["stretch_id"] == sid], page.cfg.ACTION_LINE,
                               page.sel_date, page.region.dry_months, forecast=fc_row,
                               mae=page.mae)
    st.plotly_chart(fig, width="stretch", config=charts.fig_config(), theme=None)
    c.render(c.caveat(text.chart_note(page, fc_row is not None)))
