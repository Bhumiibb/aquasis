"""The river map. Clicking a stretch selects it; the Stretch selector under the ribbon
does the same from the keyboard."""

import streamlit as st
from streamlit_folium import st_folium

from ui.map import build_map, nearest_stretch


def render(page):
    region = page.region
    m = build_map(page.lines, page.pct_by_id, st.session_state["sel_id"],
                  places=region.places, confluence_label=region.confluence_label)
    out = st_folium(m, height=560, use_container_width=True, key="map",
                    returned_objects=["last_object_clicked"])
    click = (out or {}).get("last_object_clicked")
    if click and click != st.session_state.get("last_click"):
        st.session_state["last_click"] = click
        new_id = nearest_stretch(page.lines, click["lat"], click["lng"])
        if new_id != st.session_state["sel_id"]:
            st.session_state["sel_id"] = new_id
            st.rerun()
