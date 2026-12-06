"""Headline sentence about the selected pass, then four figures in a row."""

from ui import components as c
from ui import text


def render(page):
    c.render(c.headline(text.headline(page)))
    c.render(c.figure_row(text.figures(page)))
