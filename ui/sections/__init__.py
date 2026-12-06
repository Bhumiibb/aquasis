"""One module per part of the page, each with a render function. app.py calls them in order.

  masthead       brand, tagline and the clear-pass selector
  summary        headline sentence and the four figures
  map_panel      the river map and click-to-select
  stretch_tab    one stretch: every clear pass and its forecast
  sources_tab    upstream stretches that move with the hotspot
  forecast_tab   two weeks ahead, the model and the assumptions
  dispatch_tab   the cached Gemini note and its Regenerate button
  ribbon         the river ribbon, colour key, keyboard stretch picker and data table
  footer         sources, method, boundaries caveat and build date

The sentences and numbers live in ui/text.py and ui/context.py, which have no Streamlit
calls and are covered by tests/.
"""
