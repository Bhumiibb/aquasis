# AquaSis design system

Every UI change follows this file. Character: a precise river instrument for Pune's civic
engineers. Calm, factual, local. It should look commissioned by a city water department
from a good design studio.

## Colour ("silt and chlorophyll")

| Token | Hex | Use |
| --- | --- | --- |
| ground | #E7EAE4 | Page |
| panel | #F3F5F0 | Raised surfaces |
| well | #DDE2DA | Inset, inactive |
| ink | #22282A | Text |
| ink-2 | #5B6663 | Secondary text |
| ink-3 | #606865 | Captions, axes (darkened from #8D9792 to pass WCAG AA: 4.7:1 on ground) |
| rule | #C9D0CA | Only where a division carries meaning |
| river | #5E7F86 | Water, stretches without data, map river base |
| bloom | #6B5B9A | Hyacinth flower; see below |

Coverage ramp:

| Coverage | Hex |
| --- | --- |
| 0-5% | #D3DDC6 |
| 5-15% | #A8C07E |
| 15-30% | #74A047 |
| 30-50% | #47782A |
| >50% | #2A4F1C |

- bloom is ONLY for stretches forecast to cross the 40% action line and the text that
  refers to them. Never decorative.
- No other colours. No gradients. No pure black or white.

## Type

- One family: Anek Latin (variable, wdth 75-125, wght 100-800) plus Anek Devanagari for
  Marathi. Fallback system-ui.
- Scale (px): 12, 13, 15, 18, 22, 30, 44. Body 15/1.5. Max line length 72ch.
- Figures: tabular-nums. Large figures at wdth 75, weight 600.
- Wordmark "AquaSis": wdth 125, weight 500, letter-spacing -0.01em.
- Labels: sentence case, 13px, weight 500, ink-2. Never all caps, never monospace, no
  small labels above headings.
- Numbers inside sentences: one weight step heavier than the surrounding text, same colour.

## Shape and space

- Spacing: 4, 8, 12, 16, 24, 32, 48. Page side margin 32.
- Radius by hierarchy: map 12, panels 8, inputs 6, chips 999.
- No shadows. Separate surfaces by tone (ground vs panel), not borders.
- Everything left-aligned. No centred hero.

## Mark

The Sangam: two 2px strokes (Mula from upper left, Mutha from lower left) meet and
continue right as one 3px stroke. Ink, 24px tall, inline SVG. Also the favicon.

## Layout (1440x900, wide)

- Masthead, 56px: mark, wordmark, "Mula-Mutha river observatory, Pune". Right side:
  clear-pass date selector.
- Headline: one live sentence (22-30px) about the selected pass, then 4 figures in a row.
  No cards, no borders.
- Main: map 7/12 left; panel 5/12 right with tabs Stretch, Sources, Forecast, Dispatch.
- Ribbon: full width (see Signature).
- Footer: data sources, method note, "Jurisdiction boundaries are approximate.", build date.
- The first screen shows masthead, headline, figures and the top of the map without
  scrolling.

## Signature: the river ribbon

- Full-width inline SVG. Every stretch, upstream (left) to downstream (right), is one cell.
- Cell width proportional to stretch length; coverage-ramp fill; 28px tall; 2px gaps.
- A small Sangam mark where Mula meets Mutha.
- Selected stretch: 2px ink outline.
- Forecast-to-cross stretches: a 4px bloom bar above the cell.
- Below: thin brackets labelled PCMC, Khadki Cantonment, PMC.
- Hover: "MM-17 Mundhwa, 38% on 12 Nov 2026".

## Map

- Basemap: CartoDB Positron (no labels).
- Stretches as centreline polylines: weight 7, round caps, ramp colour.
- Selected stretch: ink underlay of weight 11.
- Own place labels (Aundh, Dapodi, Sangam, Koregaon Park, Mundhwa, Kharadi) as small
  ink-2 text DivIcons.
- Zoom control bottom-right. No pins, no popup tables.

## Charts (Plotly template "aquasis")

- Transparent background.
- Ticks: Anek 12px, ink-3.
- No gridlines except faint horizontal ones in well.
- No chart titles; the panel heading is the title.
- Observations: 4px ink dots, joined only across gaps of 15 days or less.
- Forecast: dashed bloom line with a light bloom band.
- Legend off unless there are 2+ series. Mode bar off.

## Voice

- Plain civic English, sentence case, active verbs.
- Units always: "38% of channel", "about 41 t wet". Dates like "12 Nov 2026".
- No exclamation marks, no "AI-powered", no "insights", no "Welcome".
- Empty states say what to run or do next.
- Assumed numbers carry the word "assumption" next to them.

## Accessibility

- Text meets WCAG 2.2 AA contrast: 4.5:1 for every text token on ground and panel
  (ink 12.3, ink-2 4.9, ink-3 4.7 on ground). tests/test_theme.py checks this.
- Colour never carries meaning alone: every coverage colour has a number next to it in
  a tooltip, the ramp legend or the stretch table.
- The map and the ribbon have a text alternative: "Coverage by stretch" is a real HTML
  table with a caption and column headers.
- Every stretch can be picked from the keyboard with the Stretch selector under the ribbon,
  not only by clicking the map.
- Visible 2px ink focus ring on every control. Text in Marathi (or another language from
  the region profile) carries its lang attribute so screen readers switch voice.
- Region names (city, river, bodies, places) come from regions/<id>.toml; nothing in ui/
  is specific to Pune.

## Never

- Emoji; icon-pack icons.
- Gradients; glass effects; drop shadows; identical rounded cards.
- Purple or blue SaaS palette.
- Default Streamlit header, menu, footer or sidebar; default st.metric look; st.balloons.
- Default Plotly colours; rainbow, jet or viridis colour maps.
- All-caps or monospace labels.
- Strings of items joined by middle dots.
- Arrows in button text.
- Placeholder text.
