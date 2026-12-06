# AquaSis

A river observatory for Pune's Mula-Mutha. AquaSis measures floating vegetation, mostly
water hyacinth (jalparni), on every 1 km stretch from Sentinel-2 images. It forecasts each
stretch two weeks ahead and drafts a dispatch note for PMC, PCMC and Khadki Cantonment Board.

## The problem

- Thick hyacinth mats choked the river at Holkar Bridge in
  [March 2025](https://www.drishtiias.com/state-pcs-current-affairs/water-hyacinth-in-maharashtra)
  and at Mundhwa, Kharadi and Keshav Nagar in [May 2025](https://www.punekarnews.in/?p=206548).
- Clearing is reactive and split across three bodies, which
  [blame each other](https://www.freepressjournal.in/pune/pune-water-hyacinth-chokes-mula-mutha-river-at-mundhwa-civic-bodies-trade-blame):
  PMC [says](https://www.constructionworld.in/urban-infrastructure/wastewater-and-sewage-treatment/pmc-urges-pcmc--khadki----pmrda-metro-to-help-clean-mula-mutha-river/40711) the weed drifts down from PCMC and Khadki.
- No one keeps a shared, objective record of where the weed grows and when.

## What AquaSis does

- Maps coverage on 31 stretches (31.2 km), on 295 clear dry-season passes from Jan 2019 to Dec 2026.
- Shows which stretches rise and fall with Mundhwa, so the three bodies can clear in step.
- Forecasts each stretch's coverage two weeks ahead and flags stretches about to cross the 40% action line.
- Turns covered area into wet tonnes and biogas, with each assumption cited.
- Drafts a weekly dispatch note in English and Marathi: which stretch each body clears first, by when, and about how many tonnes.

![AquaSis at 1440x900, latest clear pass](outputs/qa_top.png)

## How it works

1. Sentinel-2 surface reflectance, cloud-masked with Cloud Score+ (Earth Engine).
2. River channel from OpenStreetMap polygons, cut into about 1 km stretches, each tagged
   PCMC, Khadki Cantonment or PMC (approximate).
3. A Random Forest classifies each 10 m pixel as water, floating vegetation or other.
4. Coverage per stretch on each clear pass (at least 60% of the stretch visible).
5. Attribution (lagged correlation with Mundhwa) and an XGBoost two-week forecast.
6. Gemini drafts the dispatch note from the cached figures only.
7. Streamlit shows it all, reading only cached files, so the app works offline.

## Datasets

- Sentinel-2 L2A: [`COPERNICUS/S2_SR_HARMONIZED`](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED)
  with [Cloud Score+](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_CLOUD_SCORE_PLUS_V1_S2_HARMONIZED)
- River channel and place names: [OpenStreetMap](https://www.openstreetmap.org/) via [osmnx](https://osmnx.readthedocs.io/)
- Daily temperature: [Open-Meteo historical archive](https://open-meteo.com/en/docs/historical-weather-api)
- Basemap: Esri World Light Gray Base

## Models and honest metrics

All figures are from `outputs/model_metrics.json`.

- **Classifier:** Random Forest, 100 trees, trained on 90 hand-labelled pixels from two dates (3 May and 9 Nov 2025) using B2, B3, B4, B8, B11, NDVI and MNDWI. On 27 held-out points:
  - accuracy 67% across the three classes;
  - F1 0.67 for water, 0.64 for hyacinth and 0.73 for other;
  - vegetation vs not: 70% for the RF, against 59% for a plain NDVI > 0.3 rule on the same points.
- **Forecast:** XGBoost regressor that predicts coverage 10-15 days ahead. Its inputs are current coverage, coverage 5 and 10 days earlier, the upstream neighbour's coverage, 14-day mean temperature and day of year.
  - Trained on 2019-2024 (6,841 rows) and tested on 2025-26 (2,263 rows).
  - Average error is 19.3 points, against 21.2 for a "no change" baseline. It beats the baseline, but not by much.
- **Attribution:** Pearson r between each upstream stretch and Mundhwa (mean of MM-27 and MM-28), on 5-day steps within each dry season, at lags of 0-30 days.
  - The strongest link is MM-26 Harinagar (r = 0.79).
  - Every best lag is 0 days. Stretches move with Mundhwa on the same pass, and none shows a lead. This is association, not proof.
- **Biomass:** 3.8 kg/m2 wet, an assumption. It is the March value (38 t/ha) in [Lahon et al. 2023, PeerJ](https://doi.org/10.7717/peerj.14811).
- **Biogas:** about 17 m3 per wet tonne, an assumption. It is derived from [Soeprijanto et al. 2021, IJRED](https://doi.org/10.14710/ijred.2021.21843).

## Design notes

- **Palette:** silt and chlorophyll. The page, panels and text are muted greys drawn from silty river water, and coverage is a five-step green ramp.
- **Violet** is the hyacinth flower. It is used only for stretches forecast to cross the 40% action line, and for text about them. When a stretch turns violet, clear it before it blooms and seeds.
- **Type:** [Anek](https://github.com/EkType/Anek) by Ek Type, Latin and Devanagari from one family. English and Marathi share one voice. The fonts are served locally under the SIL OFL.
- **The Sangam mark:** two thin strokes, the Mula and the Mutha, meet and run on as one heavier stroke. It is the logo and favicon, and it marks the confluence on the river ribbon.
- **The river ribbon:** every stretch upstream to downstream as one cell, with brackets for PCMC, Khadki Cantonment and PMC.
- No emoji, no default Streamlit or Plotly styling. The full system is in `DESIGN.md`.

## How to run

The app runs offline from the committed `data/processed/` and `outputs/`. To view it:

```
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt      # macOS/Linux: .venv/bin/pip
.venv/Scripts/streamlit run app.py
```

To rebuild the data, copy `.env.example` to `.env` and set these keys:
- `EE_PROJECT`: a Google Cloud project with Earth Engine enabled (run `earthengine authenticate` once);
- `GEMINI_API_KEY`;
- `GEMINI_MODEL`.

Then run each script; each one caches its output to disk:

```
python src/check_services.py   # Earth Engine, osmnx, Open-Meteo, Gemini
python src/channel.py          # channel and 1 km stretches
python src/label_tool.py       # optional: label chips (labels are already in data/processed)
python src/classifier.py       # Random Forest and metrics
python src/coverage.py         # coverage per stretch per pass (slow, Earth Engine)
python src/analysis.py         # attribution and XGBoost forecast
python src/brief.py            # Gemini dispatch note
```

`src/make_mock.py` writes sample coverage for UI work. `tools/shoot.py` takes design-QA screenshots; it needs `pip install playwright`.

## Use it on another river

Pune is just one region profile. Everything specific to a river and a city lives in
`regions/<id>.toml`:
- the bounding box, timezone and dry-season months;
- the OSM river names and flow direction;
- the hotspot reach;
- the civic bodies and their stretch ranges;
- map labels;
- an optional second language for the dispatch note.

1. Copy `regions/template.toml` to `regions/<id>.toml` and fill it in. The loader checks
   every field and stops early with a clear message, for example "bbox must be [west,
   south, east, north]".
2. Pick the region and run the pipeline as above:

   ```
   $env:AQUASIS_REGION = "<id>"       # macOS/Linux: export AQUASIS_REGION=<id>
   python src/check_services.py      # lists the river names OSM has in your box
   python src/channel.py
   ```

3. Each region writes to its own `data/processed/<id>/` and `outputs/<id>/`, so regions
   never mix. The UTM zone is computed from the box, in either hemisphere.

The detection itself is not tied to Pune. It looks for floating vegetation on open water
with Sentinel-2, which covers the whole planet every 5 days. For a new river, label a
few dozen pixels with `src/label_tool.py` before trusting the classifier.

## Code layout

```
src/aquasis/       pure logic, no Earth Engine, network or Streamlit (fully unit-tested)
  region.py        load and validate regions/<id>.toml
  geo.py           UTM zone, OSM name matching, centreline end points
  timeseries.py    dry-season labels and windows, 5-day grid, gap-aware resampling
  attribution.py   lagged correlation with the hotspot
  forecast.py      features, train/test split, action-line rule
  biomass.py       area to wet tonnes and biogas
  coverage_math.py pixel sums to coverage rows
  brief_rules.py   dispatch-note facts, prompt and reply validation
src/*.py           one pipeline step each: read, call Earth Engine/OSM/Gemini, write
ui/context.py      the numbers for the selected pass (no Streamlit)
ui/text.py         every sentence the page prints (no Streamlit)
ui/sections/       one module per part of the page (masthead, tabs, ribbon, footer)
app.py             70-line orchestrator (was 360 lines)
tests/             pytest suite
```

## Testing

```
.venv/Scripts/pip install -r requirements-dev.txt
.venv/Scripts/python -m pytest              # about 160 tests, under 30 s, no keys or network
.venv/Scripts/python -m pytest -m "not slow"  # skip the full-page Streamlit runs
```

- **Pure logic:** every function in `src/aquasis/` is tested on a small synthetic river.
  The synthetic river uses the template profile, so the tests also prove nothing depends
  on Pune.
- **Regression:** `tests/test_data_files.py` checks the committed data against its schema.
  It also rebuilds the attribution from `coverage.parquet` and compares it with
  `outputs/attribution.csv`.
- **Contract:** the Gemini reply validator is tested with nine kinds of broken replies.
  The saved dispatch note must pass it.
- **UI:** components are tested for HTML escaping, table markup and no emoji. Colour
  tokens are tested for WCAG contrast. The page text is tested sentence by sentence.
- **Whole page:** Streamlit's `AppTest` runs `app.py` headless, including the empty
  state and picking a stretch with the keyboard selector.
- **CI:** `.github/workflows/tests.yml` runs the suite on Python 3.11 and 3.13 on every push.

## Accessibility

- All text meets WCAG 2.2 AA contrast. The lightest text colour was darkened to 4.7:1
  on the page background, and a test enforces this.
- Colour never carries meaning alone. A colour key names each coverage range, and every
  stretch has its number in a tooltip and in the table.
- **Coverage by stretch** is a real HTML table with a caption and row and column headers.
  It is the text alternative to the map and the ribbon. The ribbon also has a
  screen-reader summary, for example "Highest: MM-16 Ram Housing Society, 85%".
- Every stretch can be picked from the keyboard with the Stretch selector, not only by
  clicking the map. Focus rings are visible on every control.
- The dispatch note marks each language with its `lang` attribute, so screen readers
  switch voice for Marathi.

## Limitations

- **Pixel size:** 10 m pixels mix water, mats and banks on narrow stretches, so coverage is approximate.
- **Training labels:** the classifier learned from 90 points on two dates, and it is right about 70% of the time on vegetation vs not.
- **Forecast:** it pulls very high stretches back toward the seasonal average. Read it as which stretches are rising, not exact figures.
- **Attribution:** it shows co-movement on the same pass. A lead shorter than 5 days would not show, and the data cannot say where the weed comes from.
- **Coverage gaps:** only the dry season (Oct-May) is covered, and the Mutha arm above the Sangam is not mapped.
- **Assumptions:** jurisdiction boundaries, the 40% action line, and the biomass and biogas factors are all assumptions.
- **Dispatch note:** Gemini drafts it, and someone must check it before sending. A Marathi speaker has not reviewed the Marathi yet.

## Next steps

- **Pilot with PMC and PCMC:** compare AquaSis with their clearing logs and site photos for one dry season.
- **Better classifier:** add labels from crews' photos and more dates to sharpen it.
- **Weekly run:** run the pipeline after each Sentinel-2 pass and send the dispatch note to all three bodies on the same day.
- **More rivers:** add profiles for other hyacinth-choked rivers and lakes (for example
  Bengaluru's lakes or Lake Victoria) and retrain the classifier with local labels.
