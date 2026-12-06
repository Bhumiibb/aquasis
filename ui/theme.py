"""AquaSis design tokens (DESIGN.md) and the global stylesheet."""

import streamlit as st

# Colour: silt and chlorophyll. No other colours.
GROUND = "#E7EAE4"
PANEL = "#F3F5F0"
WELL = "#DDE2DA"
INK = "#22282A"
INK_2 = "#5B6663"
INK_3 = "#606865"  # 4.7:1 on GROUND, 5.2:1 on PANEL (WCAG AA for small text)
RULE = "#C9D0CA"
RIVER = "#5E7F86"
BLOOM = "#6B5B9A"  # only for stretches forecast to cross the action line

# Coverage ramp: (upper bound of the step as a fraction, colour)
RAMP = [
    (0.05, "#D3DDC6"),
    (0.15, "#A8C07E"),
    (0.30, "#74A047"),
    (0.50, "#47782A"),
    (1.00, "#2A4F1C"),
]


def ramp_colour(frac):
    """Coverage fraction (0-1) to ramp colour; None means no valid data."""
    if frac is None:
        return RIVER
    for upper, colour in RAMP:
        if frac <= upper:
            return colour
    return RAMP[-1][1]


def bloom_rgba(alpha):
    """The bloom token at a given opacity, for the light forecast band."""
    return f"rgba(107, 91, 154, {alpha})"


# Type
FONT = "'Anek Latin', system-ui, sans-serif"
FONT_MR = "'Anek Devanagari', 'Anek Latin', system-ui, sans-serif"
SIZES = (12, 13, 15, 18, 22, 30, 44)

# Space and shape
SPACE = (4, 8, 12, 16, 24, 32, 48)
RADIUS_MAP, RADIUS_PANEL, RADIUS_INPUT, RADIUS_CHIP = 12, 8, 6, 999

_CSS = f"""
<style>
@font-face {{
  font-family: 'Anek Latin';
  src: url('/app/static/fonts/AnekLatin-Variable.ttf') format('truetype');
  font-weight: 100 800;
  font-stretch: 75% 125%;
  font-display: swap;
}}
@font-face {{
  font-family: 'Anek Devanagari';
  src: url('/app/static/fonts/AnekDevanagari-Variable.ttf') format('truetype');
  font-weight: 100 800;
  font-stretch: 75% 125%;
  font-display: swap;
}}

html, body, [data-testid="stApp"] {{
  font-family: {FONT};
}}
[data-testid="stApp"] button,
[data-testid="stApp"] input,
[data-testid="stApp"] textarea,
[data-testid="stMarkdownContainer"] {{
  font-family: inherit;
}}
[data-testid="stApp"] {{
  background: {GROUND};
  color: {INK};
  font-size: 15px;
  line-height: 1.5;
}}
.mr, .mr * {{ font-family: {FONT_MR} !important; line-height: 1.6; }}

/* Hide Streamlit chrome */
header[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
#MainMenu,
footer,
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="stSidebarCollapseButton"],
[data-testid="collapsedControl"] {{
  display: none !important;
}}

/* Page frame */
[data-testid="stMainBlockContainer"] {{
  max-width: 1440px;
  padding: 0 32px 48px;
}}
[data-testid="stMain"] {{ background: {GROUND}; }}
[data-testid="stHorizontalBlock"] {{ gap: 24px; }}

/* Tabs: quiet text tabs */
[data-testid="stTabs"] [role="tablist"] {{
  gap: 24px;
  border-bottom: 1px solid {RULE};
}}
[data-testid="stTabs"] [role="tab"] {{
  background: transparent;
  color: {INK_2};
  font-size: 15px;
  font-weight: 500;
  padding: 8px 0;
  border-bottom: 2px solid transparent;
  margin-bottom: -1px;
}}
[data-testid="stTabs"] [role="tab"] p {{ font-size: 15px; font-weight: 500; }}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {{
  color: {INK};
  border-bottom-color: {INK};
}}
[data-testid="stTabs"] [role="tab"]:hover {{ color: {INK}; }}
[data-testid="stTabs"] [data-baseweb="tab-highlight"],
[data-testid="stTabs"] [data-baseweb="tab-border"] {{
  display: none;
}}

/* Inputs: radius 6, tone not shadow */
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stNumberInput"] input,
[data-testid="stTextInput"] input {{
  background: {PANEL};
  border: none;
  border-radius: 6px;
  box-shadow: none;
  color: {INK};
}}
[data-testid="stWidgetLabel"] p {{
  font-size: 13px;
  font-weight: 500;
  color: {INK_2};
}}
[data-testid="stSlider"] [role="slider"] {{
  background: {INK};
  box-shadow: none;
}}

/* Buttons and popover trigger */
[data-testid="stBaseButton-secondary"],
[data-testid="stBaseButton-tertiary"],
[data-testid="stPopover"] button {{
  background: {WELL};
  color: {INK};
  border: none;
  border-radius: 6px;
  box-shadow: none;
  font-weight: 500;
}}
[data-testid="stBaseButton-secondary"]:hover,
[data-testid="stPopover"] button:hover {{
  background: {RULE};
  color: {INK};
}}
[data-testid="stBaseButton-primary"] {{
  background: {INK};
  color: {PANEL};
  border: none;
  border-radius: 6px;
  box-shadow: none;
}}
[data-testid="stPopoverBody"] {{
  background: {PANEL};
  border-radius: 8px;
  box-shadow: none;
  border: 1px solid {RULE};
}}

/* Expander */
[data-testid="stExpander"] details {{
  background: {PANEL};
  border: none;
  border-radius: 8px;
  box-shadow: none;
}}
[data-testid="stExpander"] summary {{
  color: {INK_2};
  font-weight: 500;
}}
[data-testid="stExpander"] summary:hover {{ color: {INK}; }}
/* No icon-font arrow: a plain "+" / "-" text cue instead */
[data-testid="stExpander"] summary [data-testid="stExpanderIcon"],
[data-testid="stExpander"] summary [data-testid="stIconMaterial"] {{ display: none; }}
[data-testid="stExpander"] summary p::after {{ content: "  +"; color: {INK_3}; }}
[data-testid="stExpander"] details[open] summary p::after {{ content: "  \\2212"; }}

/* Masthead pass selector: sized to its content, right-aligned */
.st-key-sel_date {{ max-width: 176px; margin-left: auto; }}

/* Visible ink focus ring everywhere */
[data-testid="stApp"] *:focus-visible {{
  outline: 2px solid {INK} !important;
  outline-offset: 2px;
  box-shadow: none !important;
}}

/* AquaSis components */
/* Numbers inside sentences: one weight step heavier than the text, same colour */
.aq-num {{ font-variant-numeric: tabular-nums; font-weight: 500; }}
.aq-masthead {{
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}}
.aq-brand {{ display: flex; align-items: center; gap: 12px; }}
.aq-wordmark {{
  font-size: 22px;
  font-weight: 500;
  font-stretch: 125%;
  letter-spacing: -0.01em;
  color: {INK};
}}
.aq-tagline {{ font-size: 15px; color: {INK_2}; }}
.aq-pass {{ display: flex; align-items: center; gap: 8px; font-size: 15px; color: {INK_2}; }}
.aq-pass b {{ color: {INK}; font-weight: 600; font-variant-numeric: tabular-nums; }}
.aq-headline {{
  font-size: 30px;
  line-height: 1.25;
  font-weight: 400;
  color: {INK};
  max-width: 72ch;
  margin: 24px 0 24px;
}}
.aq-figures {{
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 24px;
  margin: 0 0 32px;
}}
.aq-fig-value {{
  font-size: 44px;
  line-height: 1;
  font-weight: 600;
  font-stretch: 75%;
  font-variant-numeric: tabular-nums;
  color: {INK};
}}
.aq-fig-unit {{ font-size: 18px; font-weight: 500; color: {INK_2}; margin-left: 4px; }}
.aq-fig-label {{ font-size: 13px; font-weight: 500; color: {INK_2}; margin-top: 8px; }}
.aq-fig-note {{ font-size: 12px; color: {INK_3}; margin-top: 4px; }}
.aq-panel-heading {{
  font-size: 22px;
  font-weight: 500;
  line-height: 1.3;
  color: {INK};
  margin: 16px 0 8px;
  display: flex;
  align-items: center;
  gap: 12px;
}}
.aq-chip {{
  display: inline-block;
  border-radius: 999px;
  padding: 2px 10px;
  font-size: 13px;
  font-weight: 500;
  line-height: 1.5;
}}
.aq-chip-neutral {{ background: {WELL}; color: {INK_2}; }}
.aq-chip-sample {{ background: {RULE}; color: {INK}; }}
.aq-chip-bloom {{ background: {BLOOM}; color: {PANEL}; }}
.aq-empty {{
  background: {PANEL};
  border-radius: 8px;
  padding: 24px;
  color: {INK_2};
  font-size: 15px;
  max-width: 72ch;
}}
.aq-map-frame {{
  background: {PANEL};
  border-radius: 12px;
  min-height: 560px;
  padding: 24px;
  color: {INK_2};
}}
.aq-footer {{
  margin-top: 48px;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 24px;
  font-size: 12px;
  color: {INK_3};
}}
.aq-footer b {{ display: block; font-size: 13px; font-weight: 500; color: {INK_2}; margin-bottom: 4px; }}
.aq-sentence {{ font-size: 15px; line-height: 1.5; color: {INK}; max-width: 72ch; margin: 0 0 16px; }}
/* Map: 12 px radius, no frame */
iframe[title="streamlit_folium.st_folium"] {{
  border-radius: 12px;
  border: none;
  background: {PANEL};
}}
.leaflet-container {{ background: {PANEL}; font-family: {FONT}; }}
.aq-foot-line {{ margin: 0 0 4px; font-size: 12px; line-height: 1.5; color: {INK_3}; }}
.aq-caveat {{ font-size: 13px; line-height: 1.5; color: {INK_2}; max-width: 72ch; margin: 0 0 12px; }}
.aq-list {{ border-top: 1px solid {RULE}; margin: 4px 0 16px; }}
.aq-row {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 10px 0;
  border-bottom: 1px solid {RULE};
}}
.aq-row-title {{ display: block; font-size: 15px; font-weight: 500; color: {INK}; }}
.aq-row-sub {{ display: block; font-size: 13px; color: {INK_2}; }}
.aq-row-right {{
  display: flex;
  align-items: center;
  gap: 12px;
  white-space: nowrap;
  font-size: 15px;
  font-variant-numeric: tabular-nums;
  color: {INK};
}}
.aq-bar {{
  display: inline-block;
  width: 72px;
  height: 6px;
  background: {WELL};
  border-radius: 999px;
  overflow: hidden;
}}
.aq-bar > span {{ display: block; height: 100%; background: {INK_2}; }}
.aq-kv {{
  display: grid;
  grid-template-columns: max-content 1fr;
  gap: 6px 16px;
  font-size: 13px;
  line-height: 1.5;
  margin: 0;
}}
.aq-dispatch {{ background: {PANEL}; border-radius: 8px; padding: 16px 20px; margin: 8px 0 0; }}
.aq-dispatch-head {{
  display: grid;
  grid-template-columns: max-content 1fr;
  gap: 2px 16px;
  font-size: 13px;
  line-height: 1.5;
  margin: 0 0 12px;
  padding: 0 0 12px;
  border-bottom: 1px solid {RULE};
}}
.aq-dispatch-head dt {{ color: {INK_2}; font-weight: 500; }}
.aq-dispatch-head dd {{ color: {INK}; margin: 0; font-variant-numeric: tabular-nums; }}
.aq-dispatch-cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
.aq-dispatch-cols.aq-dispatch-one {{ grid-template-columns: 1fr; }}
/* Colour key for the coverage ramp: every colour has its range in words */
.aq-legend {{
  display: flex;
  flex-wrap: wrap;
  gap: 4px 16px;
  font-size: 12px;
  line-height: 1.5;
  color: {INK_2};
  margin: 4px 0 8px;
}}
.aq-key {{ display: inline-flex; align-items: center; gap: 6px; }}
.aq-swatch {{ display: inline-block; width: 16px; height: 10px; border-radius: 2px; }}
/* Text alternative to the map and ribbon */
.aq-table {{
  border-collapse: collapse;
  width: 100%;
  font-size: 13px;
  line-height: 1.5;
  color: {INK};
  font-variant-numeric: tabular-nums;
}}
.aq-table caption {{
  text-align: left;
  font-size: 13px;
  font-weight: 500;
  color: {INK_2};
  padding: 0 0 8px;
}}
.aq-table th, .aq-table td {{
  text-align: left;
  padding: 4px 12px 4px 0;
  border-bottom: 1px solid {RULE};
  font-weight: 400;
}}
.aq-table thead th {{ font-weight: 500; color: {INK_2}; }}
.aq-table tbody th {{ font-weight: 500; }}
.aq-table .n {{ text-align: right; }}
.aq-dispatch-lang {{ font-size: 12px; font-weight: 500; color: {INK_3}; margin: 0 0 4px; }}
.aq-dispatch-summary {{ font-size: 13px; line-height: 1.5; color: {INK}; margin: 0 0 8px; }}
.mr .aq-dispatch-summary, .mr .aq-act-reason {{ line-height: 1.6; }}
.aq-act {{ border-top: 1px solid {RULE}; padding: 8px 0; }}
.aq-act-body {{ font-size: 13px; font-weight: 600; color: {INK}; }}
.aq-act-stretch {{ font-size: 13px; font-weight: 500; color: {INK}; }}
.aq-act-meta {{ font-size: 12px; color: {INK_2}; font-variant-numeric: tabular-nums; margin: 2px 0; }}
.aq-act-reason {{ font-size: 13px; line-height: 1.5; color: {INK}; }}
.aq-dispatch-close {{ border-top: 1px solid {RULE}; padding: 8px 0 0; font-size: 13px; color: {INK_2}; }}
.aq-fine {{ font-size: 12px; line-height: 1.5; color: {INK_3}; margin: 8px 0; }}
.aq-kv dt {{ color: {INK_2}; font-weight: 500; }}
.aq-kv dd {{ color: {INK}; margin: 0; font-variant-numeric: tabular-nums; }}
/* Markdown containers add their own margins; components manage their own spacing */
[data-testid="stMarkdownContainer"]:has(> .aq-masthead, > .aq-headline, > .aq-figures, > .aq-footer) {{
  margin: 0;
}}
</style>
"""


def inject_css():
    """Inject the global stylesheet. Call once, right after st.set_page_config."""
    if hasattr(st, "html"):
        st.html(_CSS)
    else:
        st.markdown(_CSS, unsafe_allow_html=True)
