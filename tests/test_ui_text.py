"""The page context and every sentence the page prints, on the synthetic template river."""

import pandas as pd
import pytest

from ui import text
from ui.context import build_page, day_table, default_stretch, latest_forecast, pass_dates


@pytest.fixture
def page(cfg, template, stretches, coverage, forecast, attribution):
    sel = coverage["date"].max()
    return build_page(cfg, template, stretches, stretches, coverage, False, sel, fc=forecast,
                      att=attribution, metrics={"forecast": {"mae_xgb_pts": 12.0}})


def test_context_basics(page, coverage, stretches):
    assert pass_dates(coverage)[0] == coverage["date"].max()
    assert len(page.day) == len(stretches)
    assert page.on_fc_pass and page.mae == pytest.approx(0.12)
    assert page.crossing_ids == {"RV-08"}
    assert page.hotspot_body == "City corporation"
    assert page.n_measured == 10 and 0 <= page.covered <= 1
    assert page.forecast_row("RV-08")["crosses_action_line"]
    assert page.forecast_row("RV-99") is None
    assert default_stretch(page.day, stretches) == page.day.loc[page.day["pct"].idxmax(), "stretch_id"]


def test_context_without_forecast(cfg, template, stretches, coverage):
    assert latest_forecast(None) == (None, None, None)
    p = build_page(cfg, template, stretches, stretches, coverage, True, coverage["date"].min())
    assert not p.on_fc_pass and p.crossing_ids == set() and p.mae is None
    assert text.figures(p)[2][1] == text.DASH
    assert "forecast to cross" not in text.headline(p)


def test_empty_pass_defaults_to_first_stretch(stretches, coverage):
    empty = day_table(coverage, stretches, pd.Timestamp("1990-01-01"))
    assert empty.empty and default_stretch(empty, stretches) == "RV-01"


def test_headline_and_figures(page):
    h = text.headline(page)
    assert h.startswith(f"On {text.fmt_date(page.sel_date)}, floating vegetation covered")
    assert "stretch is</span>" not in h and "1</span> stretch is forecast to cross the 40%" in h
    labels = [f[0] for f in text.figures(page)]
    assert labels == ["Channel covered", "Stretches past the action line", "Expected in 14 days",
                      "Recoverable biomass"]
    assert "assumption 3.8 kg/m²" in text.figures(page)[3][3]


def test_sources_text_uses_the_region(page):
    assert text.sources_heading(page) == "Upstream stretches that move with Lower reach"
    s = text.sources_summary(page)
    assert s.startswith("Lower reach (RV-09 and RV-10) rises and falls with RV-08")
    assert "Outside City corporation the strongest links are RV-05 Place 5 (Upstream council" in s
    assert "a case for clearing in step" in s
    assert "since 2019" in text.sources_method(page)
    rows = text.sources_rows(page.att)
    assert rows[0]["value"] == "r = 0.70" and rows[0]["sub"].endswith("same pass, n = 40")


def test_forecast_text(page):
    lead, crosses = text.forecast_lead(page)
    assert lead["stretch_id"] == "RV-08" and crosses
    s = text.forecast_sentence(page)
    assert "RV-08 Place 8 is expected to cross the action line and reach" in s
    assert "84</span> t wet" in s  # 0.44 x 50,000 m2 x 3.8 kg/m2
    rows = text.forecast_rows(page)
    assert rows[0]["title"] == "RV-08 Place 8" and "Crosses 40%" in rows[0]["chip"]
    assert len(rows) == 5


def test_model_and_assumptions(page):
    pairs = text.model_pairs({"rf": {"trees": 100, "n_train": 63, "n_test": 27, "accuracy": 0.81,
                                     "f1": {"water": 0.9}}, "ndvi_rule": None}, page.fc_meta)
    assert pairs[0] == ("Classifier", "Random Forest, 100 trees, 90 hand labels")
    assert text.model_pairs({"rf": None}, {}) == []
    assert text.assumption_pairs(page)[-1] == ("Lower reach", "mean of RV-09 and RV-10")
    assert "90 hand-labelled pixels" in text.method({"rf": {"n_train": 63, "n_test": 27}})
    assert text.method({}).startswith("An NDVI > 0.3 rule")


def test_dispatch_text(template, pune):
    assert text.dispatch_empty(template).endswith("in English.")
    assert text.dispatch_empty(pune).endswith("in English and Marathi.")
    assert text.dispatch_recipients(pune) == ["PMC", "PCMC", "Khadki Cantonment Board"]
    assert text.page_title(pune) == "AquaSis | Mula-Mutha river observatory"


def test_table_rows_cover_every_stretch_in_order(page):
    rows = text.table_rows(page)
    assert [r[0] for r in rows] == [f"RV-{i:02d}" for i in range(1, 11)]
    assert all(len(r) == len(text.TABLE_HEADERS) for r in rows)
    assert rows[7][5].startswith("44% by ")
    assert rows[0][3].endswith("%")
    assert "upstream to downstream" in text.table_caption(page)


def test_ribbon_note_mentions_bloom_only_when_something_crosses(page, cfg, template, stretches,
                                                                coverage):
    assert "bloom bar" in text.ribbon_note(page)
    p = build_page(cfg, template, stretches, stretches, coverage, False, coverage["date"].min())
    assert "bloom bar" not in text.ribbon_note(p)


def test_missing_data_message():
    assert "src/channel.py" in text.missing_data(True)
    assert "src/make_mock.py" in text.missing_data(False)
