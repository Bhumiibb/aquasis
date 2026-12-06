"""Folium map per DESIGN.md: Positron no-labels, centreline polylines in the coverage ramp.

Place labels and the confluence label come from the region profile ([places] and
[channel] confluence_label in regions/<id>.toml).
"""

from html import escape

import folium
from branca.element import MacroElement, Template
from shapely.geometry import Point

from ui import theme

# DESIGN.md asks for CartoDB Positron (no labels), but CARTO now serves "API key required"
# placeholder tiles. Esri's Light Gray Base is the closest keyless, label-free basemap.
BASEMAP = ("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
           "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}")
ATTRIBUTION = "Esri, HERE, Garmin, OpenStreetMap contributors"



class _ZoomBottomRight(MacroElement):
    _template = Template(
        """
        {% macro script(this, kwargs) %}
        L.control.zoom({position: 'bottomright'}).addTo({{ this._parent.get_name() }});
        {{ this._parent.get_name() }}.attributionControl.setPrefix(false);
        {% endmacro %}
        """
    )


# Leaflet chrome restyled to DESIGN.md: Anek inside the iframe, attribution as an ink-3
# caption, zoom buttons as quiet panel-tone controls (no white boxes, borders or shadows).
_MAP_CSS = f"""
<style>
@font-face {{
  font-family: 'Anek Latin';
  src: url('/app/static/fonts/AnekLatin-Variable.ttf') format('truetype');
  font-weight: 100 800; font-stretch: 75% 125%;
}}
.leaflet-container {{ font-family: {theme.FONT}; background: {theme.PANEL}; }}
.leaflet-control-attribution.leaflet-control {{
  font-family: {theme.FONT}; font-size: 12px; line-height: 1.5; color: {theme.INK_3};
  background: {theme.PANEL}; padding: 0 8px; margin: 0; border-radius: 6px 0 0 0;
}}
.leaflet-control-attribution a {{ color: {theme.INK_3}; }}
.leaflet-bar, .leaflet-touch .leaflet-bar {{
  border: none; box-shadow: none; border-radius: 6px; overflow: hidden;
  margin: 0 12px 32px 0;
}}
.leaflet-bar a, .leaflet-touch .leaflet-bar a {{
  background: {theme.WELL}; color: {theme.INK}; border: none;
  width: 28px; height: 28px; line-height: 28px; font: 500 18px {theme.FONT};
}}
.leaflet-bar a:first-child {{ border-bottom: 1px solid {theme.RULE}; }}
.leaflet-bar a:hover {{ background: {theme.RULE}; color: {theme.INK}; }}
</style>
"""


def _label_icon(text, align="left"):
    width = 120
    return folium.DivIcon(
        icon_size=(width, 18),
        icon_anchor=(width if align == "right" else 0, 9),
        html=(
            f'<div style="font-family:{theme.FONT};font-size:12px;font-weight:500;'
            f'color:{theme.INK_2};white-space:nowrap;text-align:{align};">{escape(text)}</div>'
        ),
    )


def _coords(geom):
    return [(y, x) for x, y in geom.coords]


def label_positions(lines, places, confluence_label):
    """Own place labels (name -> (lat, lon)). The confluence label is placed from the data
    when a stretch is marked is_sangam: right-aligned just west of the confluence."""
    out = dict(places)
    if "is_sangam" in lines:
        conf = lines[lines["is_sangam"].astype(bool)]
        if len(conf):
            x0, y0 = conf.geometry.iloc[0].coords[0]
            out[confluence_label] = (y0 - 0.002, x0 - 0.006)
    return out


def build_map(lines, pct_by_id, selected_id, places=None, confluence_label="Confluence"):
    """lines: centrelines GeoDataFrame (EPSG:4326); pct_by_id: {stretch_id: fraction or None};
    places: {name: (lat, lon)} from the region profile."""
    # scroll_wheel_zoom off: scrolling the page must not zoom the map; use the +/- control
    m = folium.Map(tiles=None, zoom_control=False, control_scale=False, prefer_canvas=False,
                   scroll_wheel_zoom=False)
    m.get_root().header.add_child(folium.Element(_MAP_CSS))
    # Basemap faded so the roads sit behind the river
    folium.TileLayer(BASEMAP, attr=ATTRIBUTION, name="Light grey", max_zoom=16,
                     opacity=0.6).add_to(m)
    _ZoomBottomRight().add_to(m)

    sel = lines[lines["stretch_id"] == selected_id]
    for _, row in sel.iterrows():  # ink underlay first, so the ramp colour sits on top
        folium.PolyLine(_coords(row.geometry), color=theme.INK, weight=11, opacity=1,
                        line_cap="round", line_join="round").add_to(m)

    for _, row in lines.iterrows():
        pct = pct_by_id.get(row["stretch_id"])
        tip = f"{row['stretch_id']} {row['place']}, " + (f"{pct:.0%}" if pct is not None else "no clear data")
        folium.PolyLine(
            _coords(row.geometry),
            color=theme.ramp_colour(pct),
            weight=7,
            opacity=1,
            line_cap="round",
            line_join="round",
            tooltip=tip,
        ).add_to(m)

    for name, (lat, lon) in label_positions(lines, places or {}, confluence_label).items():
        align = "right" if name == confluence_label else "left"
        folium.Marker((lat, lon), icon=_label_icon(name, align), interactive=False).add_to(m)

    minx, miny, maxx, maxy = lines.total_bounds
    m.fit_bounds([(miny, minx), (maxy, maxx)], padding=(16, 16))
    return m


def nearest_stretch(lines, lat, lon):
    pt = Point(lon, lat)
    return lines.loc[lines.distance(pt).idxmin(), "stretch_id"]
