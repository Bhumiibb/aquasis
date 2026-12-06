"""HTML components, the map labels, the chart and the design tokens, including accessibility."""

import re

import pandas as pd
import pytest

from ui import charts, theme
from ui import components as c
from ui.map import label_positions

EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿]")


def lum(hex_colour):
    h = hex_colour.lstrip("#")
    ch = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    ch = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in ch]
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]


def contrast(a, b):
    hi, lo = sorted([lum(a), lum(b)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)


@pytest.mark.parametrize("fg", [theme.INK, theme.INK_2, theme.INK_3])
@pytest.mark.parametrize("bg", [theme.GROUND, theme.PANEL])
def test_text_colours_meet_wcag_aa(fg, bg):
    assert contrast(fg, bg) >= 4.5


def test_chip_text_contrast():
    assert contrast(theme.PANEL, theme.BLOOM) >= 4.5  # bloom chip
    assert contrast(theme.INK_2, theme.WELL) >= 4.5  # neutral chip
    assert contrast(theme.INK, theme.RULE) >= 4.5  # sample chip


@pytest.mark.parametrize("frac, colour", [
    (None, theme.RIVER), (0.0, "#D3DDC6"), (0.05, "#D3DDC6"), (0.06, "#A8C07E"),
    (0.5, "#47782A"), (0.9, "#2A4F1C"), (1.5, "#2A4F1C"),
])
def test_ramp_colour(frac, colour):
    assert theme.ramp_colour(frac) == colour


def test_components_escape_text():
    bad = '<script>alert("x")</script>'
    for html in (c.caveat(bad), c.panel_heading(bad), c.chip(bad), c.empty_state(bad),
                 c.fine_print(bad),
                 c.key_values([(bad, bad)]), c.ranked_list([{"title": bad, "sub": bad, "value": bad}]),
                 c.figure_row([(bad, bad, bad, bad)]), c.masthead(bad, tagline=bad),
                 c.data_table(bad, [bad], [[bad]])):
        assert "<script>" not in html


def test_chip_kinds():
    assert "aq-chip-bloom" in c.chip("Crosses 40%", "bloom")
    with pytest.raises(ValueError):
        c.chip("x", "loud")


def test_data_table_is_accessible():
    html = c.data_table("Coverage by stretch", ["Stretch", "Coverage"], [["RV-01", "12%"]],
                        numeric=(1,))
    assert "<caption>Coverage by stretch</caption>" in html
    assert '<th scope="col">Stretch</th>' in html and '<th scope="col" class="n">Coverage</th>' in html
    assert '<th scope="row">RV-01</th>' in html and '<td class="n">12%</td>' in html


def test_ramp_legend_names_every_range():
    html = c.ramp_legend()
    for words in ("0-5%", "5-15%", "15-30%", "30-50%", "over 50%", "no clear view"):
        assert words in html
    assert 'role="group"' in html and "aria-label" in html


@pytest.fixture
def ribbon_frame(stretches):
    return stretches


def test_ribbon_has_a_descriptive_label_and_a_cell_per_stretch(ribbon_frame):
    pct = {sid: 0.1 * i for i, sid in enumerate(ribbon_frame["stretch_id"])}
    html = c.river_ribbon(ribbon_frame, pct, "RV-03", {"RV-08"}, "4 Dec 2026")
    assert html.count("<title>") == len(ribbon_frame) + 1  # one per cell plus the document
    assert 'lang="en"' in html
    assert "Highest: RV-10 Place 10, 90%" in html
    assert "Upstream council" in html and "City corporation" in html
    label = c.ribbon_label(ribbon_frame, {}, "4 Dec 2026")
    assert label.endswith("No stretch had a clear view.")


def test_dispatch_note_marks_languages(pune, template):
    brief = {"facts": {"week_of": "7 Dec 2026", "pass_date": "4 Dec 2026"},
             "en": {"summary": "S", "actions": [{"body": "PMC", "stretch": "MM-27", "by": "18 Dec",
                                                 "tonnes": 12, "reason": "R"}]},
             "mr": {"summary": "सारांश", "actions": []}}
    html = c.dispatch_note(brief, ["PMC", "PCMC"], c.language_labels(pune.language))
    assert '<div lang="en">' in html and '<div class="mr" lang="mr">' in html
    assert "मराठी" in html and "Clear by 18 Dec, about 12 t" in html
    english_only = c.dispatch_note(brief, ["City corporation"], c.language_labels(template.language))
    assert 'lang="mr"' not in english_only and "aq-dispatch-one" in english_only


def test_no_emoji_in_any_component(stretches):
    parts = [c.masthead("4 Dec 2026", sample=True), c.ramp_legend(), c.footer(["a"], "m", "d"),
             c.river_ribbon(stretches, {}, "RV-01", set(), "d")]
    assert not any(EMOJI.search(p) for p in parts)


def test_map_labels_come_from_the_region(pune, template):
    lines = pd.DataFrame({"is_sangam": [False]})
    assert label_positions(lines, pune.places, pune.confluence_label) == pune.places
    assert "Upper reach" in label_positions(lines, template.places, "Confluence")


def test_chart_opens_on_the_season_of_the_selected_pass(pune):
    obs = pd.DataFrame({"date": pd.to_datetime(["2025-01-05", "2025-01-10", "2025-03-01"]),
                        "pct": [0.1, 0.2, 0.5]})
    fig = charts.stretch_chart(obs, 0.4, pd.Timestamp("2025-01-10"), pune.dry_months)
    start = pd.Timestamp(fig.layout.xaxis.range[0])
    assert start == pd.Timestamp("2024-10-01") - pd.Timedelta(days=5)
    ys = fig.data[0].y
    assert None in ys  # 50-day gap is not joined
    assert charts.fig_config() == {"displayModeBar": False}
