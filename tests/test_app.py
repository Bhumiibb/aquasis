"""The whole Streamlit page, run headless with Streamlit's own test runner."""

import pytest
from streamlit.testing.v1 import AppTest

import config

pytestmark = pytest.mark.slow
APP = str(config.ROOT / "app.py")


def page_text(at):
    return " ".join(m.value for m in at.markdown)


@pytest.mark.skipif(not config.STRETCHES_GEOJSON.exists(), reason="run the pipeline first")
def test_page_renders_without_errors():
    at = AppTest.from_file(APP, default_timeout=180).run()
    assert not at.exception, [e.value for e in at.exception]
    text = page_text(at)
    region = config.REGION
    assert region.tagline in text
    assert "of the measured channel" in text
    assert "aq-legend" in text and "<caption>Coverage by stretch on" in text
    assert [s.label for s in at.selectbox] == ["Clear pass", "Stretch"]
    assert "Coverage by stretch (table)" in [e.label for e in at.expander]


@pytest.mark.skipif(not config.STRETCHES_GEOJSON.exists(), reason="run the pipeline first")
def test_picking_a_stretch_from_the_keyboard_selector_updates_the_page():
    at = AppTest.from_file(APP, default_timeout=180).run()
    target = config.REGION.stretch_id(2)
    at.selectbox(key="stretch_pick").select(target).run()
    assert not at.exception
    assert at.session_state["sel_id"] == target
    assert any(m.value.startswith(f'<div class="aq-panel-heading"><span>{target},')
               for m in at.markdown)


def test_empty_state_when_there_is_no_data(monkeypatch):
    import ui.data

    monkeypatch.setattr(ui.data, "stretches", lambda: None)
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    assert "No data yet. Run src/channel.py" in page_text(at)
