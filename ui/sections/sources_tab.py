"""Sources tab: which upstream stretches move with (or lead) the hotspot."""

from ui import components as c
from ui import text


def render(page):
    if page.att is None or page.att.empty:
        c.render(c.empty_state(text.sources_empty(page)))
        return
    c.render(c.panel_heading(text.sources_heading(page)))
    c.render(c.caveat("Association, not proof. Use it to coordinate clearing, "
                      "not to assign blame."))
    c.render(c.sentence(text.sources_summary(page)))
    c.render(c.ranked_list(text.sources_rows(page.att)))
    c.render(c.caveat(text.sources_method(page)))
