"""Pure AquaSis logic: no Earth Engine, network or Streamlit, so every function is testable.

Modules
  region          load and validate a region profile (regions/<id>.toml)
  geo             UTM zone, OSM name matching, centreline end points
  timeseries      dry-season labels, the 5-day grid and gap-aware resampling
  attribution     lagged correlation of upstream stretches with the hotspot
  forecast        feature table and action-line logic for the XGBoost forecast
  biomass         area to wet tonnes and biogas
  coverage_math   pixel sums to coverage rows; channel-wide coverage
  brief_rules     facts for the dispatch note and validation of the model's reply
"""
