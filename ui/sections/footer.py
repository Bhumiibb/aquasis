"""Footer: data sources, method, boundaries caveat and build date."""

from datetime import date

from ui import components as c
from ui import text
from aquasis.brief_rules import fmt_date


def render(metrics=None):
    c.render(c.footer(text.SOURCES, text.method(metrics), fmt_date(date.today())))
