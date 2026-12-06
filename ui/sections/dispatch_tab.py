"""Dispatch tab: the cached Gemini note. Gemini is called only from the Regenerate button,
which runs src/brief.py in a subprocess (the page itself stays offline)."""

import os
import subprocess
import sys

import pandas as pd
import streamlit as st

from ui import components as c
from ui import data
from ui import text

TIMEOUT_S = 480


def regenerate(root):
    """Run src/brief.py. Returns None on success, else a short error message."""
    try:
        res = subprocess.run(
            [sys.executable, str(root / "src" / "brief.py")],
            cwd=str(root), capture_output=True, text=True, timeout=TIMEOUT_S,
            encoding="utf-8", errors="replace",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
    except subprocess.TimeoutExpired:
        return "Gemini did not answer within 8 minutes."
    if res.returncode == 0:
        return None
    tail = (res.stderr or res.stdout).strip().splitlines()[-1:] or ["unknown error"]
    return tail[0][:300]


def render(page):
    region = page.region
    brief = data.briefs()
    if brief is None:
        c.render(c.empty_state(text.dispatch_empty(region)))
    else:
        c.render(c.dispatch_note(brief, text.dispatch_recipients(region),
                                 c.language_labels(region.language)))
        c.render(c.fine_print(text.drafted_by(pd.Timestamp(brief.get("generated_at")))))
    if st.button("Regenerate", type="secondary", key="regen_brief"):
        with st.spinner("Drafting the brief with Gemini"):
            err = regenerate(page.cfg.ROOT)
        if err is None:
            st.session_state.pop("brief_error", None)
            st.rerun()
        st.session_state["brief_error"] = err
    if st.session_state.get("brief_error"):
        c.render(c.caveat("Regenerate failed, the note above is unchanged: "
                          + st.session_state["brief_error"]))
