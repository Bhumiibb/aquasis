"""The river ribbon (DESIGN.md signature), its colour key, the keyboard stretch picker and
the stretch table that is the text alternative to the map and the ribbon."""

import streamlit as st
from streamlit.components.v1 import html as st_html

from ui import components as c
from ui import text
from aquasis.brief_rules import fmt_date

RIBBON_HEIGHT = 112


def _pick():
    st.session_state["sel_id"] = st.session_state["stretch_pick"]


def render(page):
    c.render(c.panel_heading("The river, upstream to downstream"))
    c.render(c.sentence(text.ribbon_note(page)))
    st_html(c.river_ribbon(page.stretches, page.pct_by_id, st.session_state["sel_id"],
                           page.crossing_ids, fmt_date(page.sel_date)), height=RIBBON_HEIGHT)
    c.render(c.ramp_legend())

    ids = page.stretches["stretch_id"].tolist()
    st.session_state["stretch_pick"] = st.session_state["sel_id"]
    pick_col, _ = st.columns([3, 9])
    with pick_col:
        st.selectbox("Stretch", ids, key="stretch_pick",
                     format_func=lambda s: f"{s} {page.names[s]}", on_change=_pick)
    c.render(c.fine_print(text.KEYBOARD_NOTE))
    with st.expander("Coverage by stretch (table)"):
        c.render(c.data_table(text.table_caption(page), text.TABLE_HEADERS,
                              text.table_rows(page), numeric=text.TABLE_NUMERIC))
