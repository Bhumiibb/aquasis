"""Small AquaSis UI pieces. Each returns an HTML string; render() puts it on the page."""

from html import escape
from pathlib import Path

import streamlit as st

from ui import theme

STATIC = Path(__file__).resolve().parent.parent / "static"
FAVICON_SVG = STATIC / "favicon.svg"
FAVICON_PNG = STATIC / "favicon.png"

# Sangam mark geometry on a 36 x 24 grid: Mula from upper left, Mutha from lower left,
# meeting at (18, 12) and continuing right as one heavier stroke.
_MULA = "M2 4 C10 4 12 12 18 12"
_MUTHA = "M2 20 C10 20 12 12 18 12"
_SANGAM = "M18 12 H34"


def render(html):
    """Render an HTML string. st.markdown keeps inline SVG, which st.html's sanitiser strips.

    Pass single-line HTML (no indented lines) so Markdown never reads it as a code block.
    """
    st.markdown(html, unsafe_allow_html=True)


def num(value):
    """Wrap a number inside a sentence: one weight step heavier, tabular figures."""
    return f'<span class="aq-num">{escape(str(value))}</span>'


def sangam_mark(size=24, colour=theme.INK):
    """The Sangam mark as inline SVG, `size` px tall."""
    width = round(size * 36 / 24)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{size}" '
        f'viewBox="0 0 36 24" fill="none" stroke="{colour}" stroke-linecap="round" '
        f'role="img" aria-label="AquaSis">'
        f'<path d="{_MULA}" stroke-width="2"/>'
        f'<path d="{_MUTHA}" stroke-width="2"/>'
        f'<path d="{_SANGAM}" stroke-width="3"/>'
        f"</svg>"
    )


def sangam_img(size=24):
    """The Sangam SVG as an <img> data URI: Streamlit's HTML sanitiser drops raw <svg>."""
    import base64

    data = base64.b64encode(sangam_mark(size).encode("utf-8")).decode("ascii")
    width = round(size * 36 / 24)
    return (
        f'<img src="data:image/svg+xml;base64,{data}" width="{width}" height="{size}" '
        'alt="AquaSis" style="display:block">'
    )


def _bezier(p0, p1, p2, p3, steps=48):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        x = u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def save_mark_assets():
    """Write static/favicon.svg and a 64 px static/favicon.png of the Sangam mark."""
    from PIL import Image, ImageDraw

    STATIC.mkdir(parents=True, exist_ok=True)
    FAVICON_SVG.write_text(sangam_mark(24), encoding="utf-8")

    # Draw at 16x on a 36x36 grid (mark centred vertically), then downsample to 64 px.
    k, pad = 16, 6
    big = Image.new("RGBA", (36 * k, 36 * k), (0, 0, 0, 0))
    draw = ImageDraw.Draw(big)
    ink = tuple(int(theme.INK[i : i + 2], 16) for i in (1, 3, 5)) + (255,)

    def scaled(points):
        return [(x * k, (y + pad) * k) for x, y in points]

    for curve in (((2, 4), (10, 4), (12, 12), (18, 12)), ((2, 20), (10, 20), (12, 12), (18, 12))):
        draw.line(scaled(_bezier(*curve)), fill=ink, width=int(2.4 * k), joint="curve")
    draw.line(scaled([(18, 12), (34, 12)]), fill=ink, width=int(3.4 * k))
    for x, y in ((2, 4), (2, 20), (34, 12)):  # round caps
        r = (1.2 if x == 2 else 1.7) * k
        cx, cy = x * k, (y + pad) * k
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ink)
    big.resize((64, 64), Image.LANCZOS).save(FAVICON_PNG)


RIBBON_W, RIBBON_H = 1376, 96
_CELL_Y, _CELL_H, _GAP = 22, 28, 2


def ribbon_label(stretches, pct_by_id, date_label):
    """Screen-reader summary of the ribbon: what it shows and its highest stretch."""
    n = len(stretches)
    seen = {k: v for k, v in pct_by_id.items() if v is not None}
    text = (f"River ribbon: {n} stretches from upstream to downstream, coloured by "
            f"floating vegetation on {date_label}.")
    if seen:
        top = max(seen, key=seen.get)
        place = dict(zip(stretches["stretch_id"], stretches["place"])).get(top, "")
        text += (f" Highest: {top} {place}, {seen[top]:.0%}. {len(seen)} of {n} stretches "
                 "had a clear view. The table under the ribbon lists every stretch.")
    else:
        text += " No stretch had a clear view."
    return text


def river_ribbon(stretches, pct_by_id, selected_id, forecast_ids, date_label):
    """Signature element (DESIGN.md): every stretch upstream to downstream as one cell.

    Returns a full HTML document for components.html: Streamlit strips raw <svg> from
    markdown, and an iframe keeps the per-cell <title> hover text working.
    """
    rows = stretches.sort_values("order")
    total = rows["length_m"].sum()
    usable = RIBBON_W - _GAP * (len(rows) - 1)
    x = 0.0
    cells, extents = [], []
    for _, r in rows.iterrows():
        w = usable * r["length_m"] / total
        pct = pct_by_id.get(r["stretch_id"])
        fill = theme.ramp_colour(pct)
        tip = (f"{r['stretch_id']} {r['place']}, {pct:.0%} on {date_label}" if pct is not None
               else f"{r['stretch_id']} {r['place']}, no clear view on {date_label}")
        cells.append(
            f'<rect x="{x:.1f}" y="{_CELL_Y}" width="{w:.1f}" height="{_CELL_H}" fill="{fill}">'
            f"<title>{escape(tip)}</title></rect>"
        )
        if r["stretch_id"] in forecast_ids:
            cells.append(f'<rect x="{x:.1f}" y="{_CELL_Y - 8}" width="{w:.1f}" height="4" '
                         f'fill="{theme.BLOOM}"/>')
        if r["stretch_id"] == selected_id:
            cells.append(f'<rect x="{x + 1:.1f}" y="{_CELL_Y + 1}" width="{max(w - 2, 1):.1f}" '
                         f'height="{_CELL_H - 2}" fill="none" stroke="{theme.INK}" '
                         'stroke-width="2"/>')
        if r.get("is_sangam"):
            mx = x
            cells.append(
                f'<g transform="translate({mx - 9:.1f},{_CELL_Y - 20}) scale(0.5)" fill="none" '
                f'stroke="{theme.INK}" stroke-linecap="round">'
                f'<path d="{_MULA}" stroke-width="2.5"/><path d="{_MUTHA}" stroke-width="2.5"/>'
                f'<path d="{_SANGAM}" stroke-width="3.5"/></g>'
            )
        extents.append((r["jurisdiction"], x, x + w))
        x += w + _GAP

    # Jurisdiction brackets: contiguous runs of the same body
    runs = []
    for body, x0, x1 in extents:
        if runs and runs[-1][0] == body:
            runs[-1][2] = x1
        else:
            runs.append([body, x0, x1])
    by = _CELL_Y + _CELL_H + 10
    brackets = []
    for body, x0, x1 in runs:
        a, b = x0 + 1, x1 - 1
        brackets.append(
            f'<path d="M{a:.1f} {by - 5} V{by} H{b:.1f} V{by - 5}" fill="none" '
            f'stroke="{theme.INK_3}" stroke-width="1"/>'
            f'<text x="{a:.1f}" y="{by + 18}" class="lbl">{escape(body)}</text>'
        )

    label = escape(ribbon_label(rows, pct_by_id, date_label), quote=True)
    svg = (
        f'<svg viewBox="0 0 {RIBBON_W} {RIBBON_H}" width="100%" style="display:block" '
        f'xmlns="http://www.w3.org/2000/svg" role="img" '
        f'aria-label="{label}">{"".join(cells)}{"".join(brackets)}</svg>'
    )
    return (
        '<!doctype html><html lang="en"><head><title>River ribbon</title><style>'
        "@font-face{font-family:'Anek Latin';src:url('/app/static/fonts/AnekLatin-Variable.ttf') "
        "format('truetype');font-weight:100 800;font-stretch:75% 125%;}"
        f"html,body{{margin:0;padding:0;background:{theme.GROUND};}}"
        f".lbl{{font-family:{theme.FONT};font-size:13px;font-weight:500;fill:{theme.INK_2};}}"
        "rect{cursor:default;}"
        f"</style></head><body>{svg}</body></html>"
    )


def masthead(date_label=None, sample=False, tagline="River observatory"):
    """Mark, wordmark and tagline on the left; the selected clear pass on the right.

    Pass date_label=None when the clear-pass selector widget sits beside it instead.
    tagline comes from the region profile (Region.tagline).
    """
    chip_html = chip("Sample data", "sample") if sample else ""
    right = ""
    if date_label is not None:
        right = (f'<div class="aq-pass">{chip_html}<span>Clear pass</span>'
                 f"<b>{escape(date_label)}</b></div>")
    elif sample:
        right = f'<div class="aq-pass">{chip_html}</div>'
    return (
        '<div class="aq-masthead">'
        f'<div class="aq-brand">{sangam_img(24)}'
        '<span class="aq-wordmark">AquaSis</span>'
        f'<span class="aq-tagline">{escape(tagline)}</span></div>'
        f"{right}</div>"
    )


def sentence(text):
    """A plain sentence under a panel heading. May contain num() spans."""
    return f'<div class="aq-sentence">{text}</div>'


def headline(sentence):
    """One live sentence about the selected pass. May contain num() spans."""
    return f'<div class="aq-headline">{sentence}</div>'


def figure_row(items):
    """Four figures in a row, no cards. items: (label, value, unit, note)."""
    cells = []
    for label, value, unit, note in items:
        unit_html = f'<span class="aq-fig-unit">{escape(unit)}</span>' if unit else ""
        note_html = f'<div class="aq-fig-note">{escape(note)}</div>' if note else ""
        cells.append(
            "<div>"
            f'<div class="aq-fig-value">{escape(str(value))}{unit_html}</div>'
            f'<div class="aq-fig-label">{escape(label)}</div>'
            f"{note_html}</div>"
        )
    return f'<div class="aq-figures">{"".join(cells)}</div>'


def panel_heading(text, chip_html=""):
    """Heading for a panel or tab; it is also the title of any chart beneath it."""
    return f'<div class="aq-panel-heading"><span>{escape(text)}</span>{chip_html}</div>'


def chip(text, kind="neutral"):
    """Pill label. kind: neutral, bloom (forecast to cross only) or sample."""
    if kind not in ("neutral", "bloom", "sample"):
        raise ValueError(f"unknown chip kind: {kind}")
    return f'<span class="aq-chip aq-chip-{kind}">{escape(text)}</span>'


def caveat(text):
    """A short ink-2 qualifier that sits under a heading (association, assumptions)."""
    return f'<div class="aq-caveat">{escape(text)}</div>'


def ranked_list(rows):
    """Rows of a ranked list, no cards. Each row is a dict with keys:
    title, sub (small ink-2 line), value (right-aligned text), bar (0-1 or None),
    chip (chip HTML or "").
    """
    out = []
    for r in rows:
        bar = ""
        if r.get("bar") is not None:
            w = max(0.0, min(1.0, float(r["bar"]))) * 100
            bar = f'<span class="aq-bar"><span style="width:{w:.0f}%"></span></span>'
        sub = f'<span class="aq-row-sub">{escape(r["sub"])}</span>' if r.get("sub") else ""
        out.append(
            '<div class="aq-row"><div class="aq-row-main">'
            f'<span class="aq-row-title">{escape(r["title"])}</span>{sub}</div>'
            f'<div class="aq-row-right">{r.get("chip", "")}{bar}'
            f'<span>{escape(str(r.get("value", "")))}</span></div></div>'
        )
    return f'<div class="aq-list">{"".join(out)}</div>'


def key_values(pairs):
    """Two-column list of (label, value) for model and assumption details."""
    cells = "".join(f"<dt>{escape(k)}</dt><dd>{escape(v)}</dd>" for k, v in pairs)
    return f'<dl class="aq-kv">{cells}</dl>'


def ramp_legend():
    """The coverage ramp with its ranges in words, so colour never stands alone."""
    items, lower = [], 0
    for upper, colour in theme.RAMP:
        hi = round(upper * 100)
        text = f"{lower}-{hi}%" if hi < 100 else f"over {lower}%"
        items.append(f'<span class="aq-key"><span class="aq-swatch" style="background:{colour}">'
                     f"</span>{text}</span>")
        lower = hi
    items.append(f'<span class="aq-key"><span class="aq-swatch" style="background:{theme.RIVER}">'
                 "</span>no clear view</span>")
    return (f'<div class="aq-legend" role="group" aria-label="Colour key: floating vegetation '
            f'cover">{"".join(items)}</div>')


def data_table(caption, headers, rows, numeric=()):
    """An accessible HTML table: caption, column headers with scope, a row header first.

    numeric: indexes of columns to right-align with tabular figures.
    """
    def cls(i):
        return ' class="n"' if i in numeric else ""

    def cell(i, v, tag):
        scope = ' scope="row"' if tag == "th" else ""
        return f"<{tag}{scope}{cls(i)}>{escape(str(v))}</{tag}>"

    head = "".join(f'<th scope="col"{cls(i)}>{escape(h)}</th>' for i, h in enumerate(headers))
    body = "".join(
        "<tr>" + "".join(cell(i, v, "th" if i == 0 else "td") for i, v in enumerate(r)) + "</tr>"
        for r in rows
    )
    return (f'<table class="aq-table"><caption>{escape(caption)}</caption>'
            f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>")


EN_LABELS = {"code": "en", "label": "English", "by": "Clear by", "about": "about",
             "tonnes": "t", "css": ""}


def language_labels(language):
    """Dispatch labels for a region Language (or None for English only)."""
    if language is None:
        return None
    css = "mr" if language.script.lower() == "devanagari" else ""
    return {"code": language.code, "label": language.label, "by": language.by,
            "about": language.about, "tonnes": language.tonnes, "css": css}


def _dispatch_column(part, labels):
    """One language column of the dispatch note. labels: EN_LABELS or language_labels()."""
    by_label, t_label, t_unit = labels["by"], labels["about"], labels["tonnes"]
    acts = []
    for a in part.get("actions", []):
        tonnes = a.get("tonnes", "")
        tonnes = f"{tonnes:,.0f}" if isinstance(tonnes, (int, float)) else str(tonnes)
        acts.append(
            '<div class="aq-act">'
            f'<div class="aq-act-body">{escape(str(a.get("body", "")))}</div>'
            f'<div class="aq-act-stretch">{escape(str(a.get("stretch", "")))}</div>'
            f'<div class="aq-act-meta">{escape(by_label)} {escape(str(a.get("by", "")))}, '
            f"{escape(t_label)} {escape(tonnes)} {escape(t_unit)}</div>"
            f'<div class="aq-act-reason">{escape(str(a.get("reason", "")))}</div>'
            "</div>"
        )
    closing = part.get("closing", "")
    closing_html = f'<div class="aq-dispatch-close">{escape(closing)}</div>' if closing else ""
    css = f' class="{labels["css"]}"' if labels["css"] else ""
    return (
        f'<div{css} lang="{escape(labels["code"])}">'
        f'<div class="aq-dispatch-lang">{escape(labels["label"])}</div>'
        f'<div class="aq-dispatch-summary">{escape(part.get("summary", ""))}</div>'
        f'{"".join(acts)}{closing_html}</div>'
    )


def dispatch_note(brief, recipients, second=None):
    """Municipal dispatch note: header block, then English and the region's language
    side by side. recipients: the bodies in dispatch order; second: language_labels()."""
    facts = brief.get("facts", {})
    head = (
        '<dl class="aq-dispatch-head">'
        f"<dt>To</dt><dd>{escape(', '.join(recipients))}</dd>"
        f"<dt>Week of</dt><dd>{escape(facts.get('week_of', ''))}</dd>"
        f"<dt>From</dt><dd>Sentinel-2 pass of {escape(facts.get('pass_date', ''))}</dd>"
        "</dl>"
    )
    cols = _dispatch_column(brief.get("en", {}), EN_LABELS)
    one = " aq-dispatch-one"
    if second and second["code"] in brief:
        cols += _dispatch_column(brief.get(second["code"], {}), second)
        one = ""
    return f'<div class="aq-dispatch">{head}<div class="aq-dispatch-cols{one}">{cols}</div></div>'


def fine_print(text):
    """Small ink-3 line, e.g. who drafted a text and what to check."""
    return f'<div class="aq-fine">{escape(text)}</div>'


def empty_state(text):
    """Calm empty state that says what to run or do next."""
    return f'<div class="aq-empty">{escape(text)}</div>'


def map_frame(text):
    """12 px-radius frame where the map will sit; shows a note until the map exists."""
    return f'<div class="aq-map-frame">{escape(text)}</div>'


def footer(sources, method="", build_date=""):
    """Data sources, method note, jurisdiction caveat and build date."""
    src_html = "".join(f'<div class="aq-foot-line">{escape(s)}</div>' for s in sources)
    return (
        '<div class="aq-footer">'
        f"<div><b>Data</b>{src_html}</div>"
        f'<div><b>Method</b><div class="aq-foot-line">{escape(method)}</div></div>'
        '<div><b>Boundaries</b><div class="aq-foot-line">'
        "Jurisdiction boundaries are approximate.</div></div>"
        f'<div><b>Build</b><div class="aq-foot-line">{escape(build_date)}</div></div>'
        "</div>"
    )
