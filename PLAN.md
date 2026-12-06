# AquaSis build plan, 6 Dec 2026

Feature freeze 17:30. Submit by 17:50. Hard deadline 18:00.

## M0 Skeleton + service checks (14:05-14:25)
- Goal: folders, config and proof that every external service works. No features.
- Files: src/config.py, src/check_services.py, app.py (placeholder), requirements.txt,
  .env.example, .gitignore
- Done when: check_services.py prints PASS for Earth Engine, osmnx, Open-Meteo and Gemini.
- Fallback if late: Earth Engine auth broken -> Planetary Computer (sentinel-2-l2a, SCL
  cloud mask), same output files.
- Status: done. 4x PASS (Earth Engine: 5 scenes in March 2025; osmnx: 33 river polygons,
  10 river lines; Open-Meteo; Gemini). venv on Python 3.13 (3.11 not installed);
  Streamlit 1.68.0. osmnx cache lives in data/raw/osmnx.

## M1 Design foundation (14:25-14:40)
- Goal: theme, offline fonts, Plotly template, HTML components; an empty branded page.
- Files: static/fonts/, .streamlit/config.toml, ui/theme.py, ui/charts.py,
  ui/components.py, app.py
- Done when: no Streamlit default chrome is visible, text renders in Anek, colours match
  DESIGN.md.
- Fallback if late: system-ui font; style only tabs, selectbox and buttons.
- Status: done. Anek variable fonts served from static/fonts (also registered as
  theme.fontFaces); default chrome hidden; Plotly template "aquasis" registered.
  Gotcha: Streamlit strips raw <svg> from HTML, so the Sangam mark renders as a
  data-URI <img>; the ribbon (M5) will need the same trick or components.html.
  App runs at http://localhost:8501 (log: outputs/streamlit.log).

## M2 Channel mask + stretches (14:40-15:10)
- Goal: Mula-Mutha channel polygon and centreline cut into ~1 km stretches, ordered
  upstream to downstream, with approximate jurisdiction.
- Files: src/channel.py, data/processed/stretches.geojson,
  data/processed/centrelines.geojson, outputs/stretches.png
- Done when: stretches.png shows a continuous river and I have confirmed the
  PCMC / Khadki Cantonment / PMC boundaries.
- Fallback if late: main stem only (Mula to Sangam to Kharadi), no Mutha arm; buffer the
  OSM line 35 m everywhere.
- Status: done. Jurisdiction confirmed and applied (approximate): PCMC MM-01..MM-12,
  Khadki Cantonment MM-13..MM-19, PMC MM-20..MM-31.
  src/channel.py built 31 stretches over 31.2 km (Mula from the
  west edge of BBOX to the Sangam at MM-20, Mula-Mutha to 1.5 km past Kharadi), all 31
  with measured OSM-polygon width >= 40 m, 2.99 km2 channel. Mutha arm left out (keeps the
  ribbon one-dimensional); JRC not used (OSM polygons cover the whole line).

## M3 Labels + Random Forest + metrics (15:10-15:45)
- Goal: about 60 hand labels from image chips; an RF classifier with an honest metric.
- Files: src/label_tool.py, outputs/label_sheet_<date>.png,
  data/processed/labels_template.csv, src/classifier.py, outputs/model_metrics.json
- Done when: model_metrics.json holds RF accuracy, per-class F1, the confusion matrix, and
  the NDVI > 0.3 rule's accuracy on the same test points.
- Fallback if late: labels not done by 15:40 -> NDVI > 0.3 rule, recorded in
  model_metrics.json.
- Status: done. 90 hand labels (42 hyacinth, 30 water, 18 other) on 2025-05-03 and
  2025-11-09. RF 66.7% overall on 27 test points (F1 water 0.67, hyacinth 0.64, other
  0.73); floating vs not: RF 70.4%, NDVI > 0.3 rule 59.3% on the same points.
  classifier_used = rf. Training rows saved to data/processed/rf_training.csv.
  Gotcha: Excel rewrites dates as dd-mm-yyyy; classifier.py reads either.

## M4 Coverage time series in background + mock data (15:45-15:55)
- Goal: per-stretch coverage for every clear dry-season pass 2019-2026, newest years
  first, running in the background; mock data with the same schema so UI work continues.
- Files: src/coverage.py, data/processed/coverage_<year>.parquet,
  data/processed/coverage.parquet, outputs/coverage.log, src/make_mock.py,
  data/processed/coverage_mock.parquet
- Done when: coverage.log is advancing and coverage_mock.parquet exists.
- Fallback if late: wide_enough stretches only, split each year in halves, drop years
  before 2022.
- Status: done 17:32. coverage.parquet: 9,054 rows, usable passes 2019-2026:
  43/42/31/30/36/34/38/41. Checks: Mar 2025 Holkar Bridge (MM-14..16) mean 76%, max 100%
  (matches news); May 2025 Mundhwa (MM-27..28) mean 29%, max 38% (moderate, below the
  40% line); Mar-May mean 51% vs Nov-Dec 32%. coverage_mock.parquet also exists.
  Gotcha: one getInfo per year fails with "Too many concurrent aggregations" when the
  RF is used, so coverage.py makes one getInfo per pass with backoff.
  Check progress: tail -5 outputs/coverage.log

## M5 App: masthead, map, ribbon, stretch panel (15:55-16:40)
FULL SCREEN MUST EXIST BY 16:40.
- Goal: the whole first screen on mock or real data.
- Files: app.py, ui/map.py, ui/components.py, ui/charts.py, ui/theme.py
- Done when: at 1440x900 the masthead, headline, figures, map, ribbon and the Stretch and
  Sources tabs render; a map click or the stretch selectbox updates panel and ribbon.
- Fallback if late: drop the river x time chart; stretch selection by selectbox only.
- Status: part 1 done (Prompt 8): masthead with clear-pass selector and Sample data chip,
  live headline, four figures, folium map coloured by coverage, map click selects the
  nearest stretch, Stretch tab heading + sentence. Runs on real coverage.parquet as years
  land. Gotchas: CARTO Positron tiles now return "API key required", so the map uses
  Esri World Light Gray Base (keyless, no labels); Streamlit on OneDrive does not always
  reload changed ui/ modules, so restart the server after ui/ edits.
  Part 2: river ribbon done (cells proportional to length, ramp fill, Sangam mark,
  selected outline, bloom bar hook, PCMC / Khadki Cantonment / PMC brackets, hover text)
  rendered via components.html; "Stretch" selectbox under it synced with the map.
  Part 3 (with M6): Stretch tab chart (every clear pass, dots joined across gaps of 15
  days or less, dashed 40% action line, dashed bloom forecast line with a band of plus or
  minus the test MAE; opens on the selected pass's dry season, double-click for all
  years); biomass and biogas in the Stretch sentence; Assumptions expander with
  citations. Map scroll-wheel zoom turned off so page scrolling doesn't zoom the map.
  Not built: Sources river x time heatmap (cut list item 3).

## M6 Attribution + XGBoost forecast wired in (16:40-17:00)
- Goal: upstream stretches that lead Mundhwa (lag, r, n) and a 2-week forecast per
  stretch, shown in the app.
- Files: src/analysis.py, data/raw/temp.parquet, outputs/attribution.csv,
  outputs/forecast.csv, outputs/model_metrics.json
- Done when: forecast MAE and persistence-baseline MAE are printed and saved; the app shows
  the ranked sources, the forecast list and bloom on stretches forecast to cross 40%.
- Fallback if late: if XGBoost doesn't beat persistence, or correlations are weak, present
  that part as exploratory.
- Status: done. src/analysis.py: 5-day grid ending on the latest pass, interpolation only
  inside a dry season across gaps of 15 days or less.
  Attribution (Mundhwa = mean of MM-27 and MM-28, lags 0-30 days): every best lag is
  0 days, so the app says "move with Mundhwa on the same pass", not "lead". Top: MM-26
  Harinagar r 0.79; outside PMC MM-14 Vishrantwadi (Khadki) r 0.61, MM-03 Pimple Nilakh
  (PCMC) r 0.60; n about 334. Caveat shown: "Association, not proof."
  Forecast: XGBoost (300 trees, depth 3), target 10-15 days ahead; train to 2024, test
  2025-26 (n 2,263): MAE 19.3 pts vs persistence 21.2 pts, beats persistence. From
  4 Dec 2026: MM-27 Mundhwa 39% -> 41%, the 1 stretch forecast to cross 40%. The model
  pulls very high stretches toward the seasonal mean (mean 48% -> 39%); stated as a limit.
  App: headline, "Expected in 14 days" figure and ribbon bloom bar appear only on the
  forecast's base pass (other passes show an em dash and say why); Forecast tab lists the
  top 5 plus any crossing stretch, with Model and Assumptions expanders.
  Assumptions (src/config.py): wet biomass 3.8 kg/m2 (Lahon et al. 2023, PeerJ,
  March value 38 t/ha); biogas about 17 m3 per wet tonne (derived from Soeprijanto et
  al. 2021, IJRED).

## M7 Gemini dispatch brief (17:00-17:15)
- Goal: an English + Marathi dispatch note for PMC, PCMC and Khadki Cantonment Board,
  built from cached facts.
- Files: src/brief.py, outputs/briefs.json, Dispatch tab in app.py and ui/
- Done when: the Dispatch tab shows both columns from briefs.json and Regenerate works.
- Fallback if late: English only (cut list item 4).
- Status: done. src/brief.py builds facts for the latest pass: top 5 by forecast plus
  any stretch forecast to cross and the top stretch per body (the top 5 alone had no PMC
  stretch), with status, current/forecast %, wet tonnes and biogas from the assumptions,
  and the attribution (same pass, no lead). Gemini returns strict JSON, validated (3
  actions, one per body, stretch ids and tonnes must come from the facts, no emoji,
  Devanagari Marathi) and retried once with the reason. Cached to outputs/briefs.json
  with generated_at, the model used and the facts.
  Current brief: PMC MM-27 Mundhwa about 209 t (39% -> 41%, crosses); PCMC MM-05 Aundh
  about 89 t (80% -> 50%); Khadki Cantonment Board MM-16 about 138 t (85% -> 47%); all
  by 18 Dec 2026, week of 7 Dec 2026.
  Gotcha: Gemini was overloaded (503/504/429) on 6 Dec; brief.py has a 90 s request
  timeout, one retry per model, then falls back through GEMINI_FALLBACK_MODELS
  (3.7-flash, 3.6-flash, 3.5-flash, 3.1-flash-lite; 404s skipped). The current brief came
  from gemini-3.6-flash after about 6 minutes. Regenerate in the app runs brief.py
  (8-minute cap) and keeps the old note if it fails.
  Dispatch tab: header block (To, Week of, From pass), English and Marathi columns, each
  action as body, stretch, clear by, about N t, reason; ink-3 "Drafted by Gemini ...
  Check before sending."; quiet Regenerate button. Marathi not yet checked by a speaker.

## M8 Design QA pass (17:15-17:30), then FEATURE FREEZE
- Goal: screenshot the app, critique it against DESIGN.md, fix the top issues in ui/ only.
- Files: tools/shoot.py, outputs/qa_top.png, outputs/qa_full.png, ui/
- Done when: before and after screenshots exist and the top 8 issues are fixed.
- Fallback if late: a manual screenshot instead of Playwright; fix the top 3 issues.
- Status: done. tools/shoot.py drives the installed Microsoft Edge through Playwright
  (channel="msedge"): the Chromium download failed with ENOSPC, C: has about 0.5 GB free.
  Before: outputs/qa_top_before.png, qa_full_before.png. After: qa_top_after.png,
  qa_full_after.png. Fixed, ui/ only: (1) Leaflet attribution restyled to an Anek 12px
  ink-3 caption; (2) zoom control in well tone, no white boxes, borders or shadow;
  (3) chart "Action line 40%" label moved to the right margin, off the data; (4) Sangam
  map label moved clear of the river line; (5) basemap faded to 0.6 so roads sit behind
  the river; (6) expander icon-font arrows replaced by a text "+"/"-"; (7) masthead pass
  selector sized to its content; (8) Anek loaded inside the map iframe. Removed one
  decorative element: the footer's top rule (spacing and tone already separate it).
  Already fine: first screen shows masthead, headline, figures and top of the map; left
  edges align at 32px; no emoji, default blue/red or default Plotly colours; bloom only on
  the forecast-to-cross stretch.

## M9 Final check, README, pitch, video, submit (17:30-17:50)
- Goal: ship.
- Files: README.md, pitch script, demo video
- Done when: the app runs on real coverage.parquet (no Sample data chip), no secrets in the
  repo or its history, repo pushed, video saved, submission confirmed.
- Fallback if late: submit at 17:50 with whatever exists; the video is the backup for the
  live demo.
- Status: README.md written (115 lines): problem with news links (Drishti IAS, Punekar
  News, Free Press Journal, Construction World), what it does, screenshot
  (outputs/qa_top.png, copy of qa_top_after.png), pipeline, datasets, honest metrics,
  design notes, how to run, limitations, next steps. Pitch script skipped at the user's
  request. Final check done: app on real coverage.parquet (no Sample chip); every
  pipeline script reran from cache with identical outputs (log: outputs/final_check.log);
  only failure was Gemini 503 overload in check_services.py. label_tool.py now refuses to
  overwrite existing hand labels (pass --force). No key in the working tree; .env is
  gitignored. Not done (needs git, user's call): git history check, commit, push; video.

## M10 Testability, accessibility and other rivers (after submission, 6 Dec 2026)
- Goal: raise the testing (0/100) and accessibility (30/100) scores, and make the tool
  usable for rivers outside Pune, without changing any Pune result.
- Status: done.
  - **Region profiles:** regions/pune.toml and regions/template.toml, loaded and validated
    by src/aquasis/region.py.
    - Picked with the AQUASIS_REGION environment variable.
    - Each region writes to its own data/processed/<id>/ and outputs/<id>/; Pune keeps
      the top-level folders.
    - The UTM zone is computed from the box.
  - **Pure package src/aquasis/:** region, geo, timeseries, attribution, forecast,
    biomass, coverage_math and brief_rules.
    - The pipeline scripts now only read, call services and write.
    - One fix found by a test: a flat series could get a meaningless r (float std of
      about 1e-17), so the guard now uses nunique.
  - **app.py split:** from 360 lines to 70.
    - The numbers are in ui/context.py and the sentences in ui/text.py; neither calls
      Streamlit.
    - Each part of the page is a module in ui/sections/.
  - **Accessibility:**
    - ink-3 darkened from #8D9792 (2.5:1) to #606865 (4.7:1); DESIGN.md updated.
    - Colour key for the ramp.
    - "Coverage by stretch" HTML table with a caption and headers, as the text
      alternative to the map and ribbon.
    - The ribbon has a screen-reader summary.
    - Keyboard note beside the Stretch selector.
    - Dispatch columns carry lang attributes.
  - **Tests:** 158 pytest tests in tests/, 11 s locally.
    - pyproject.toml holds the pytest config; requirements-dev.txt adds pytest.
    - .github/workflows/tests.yml runs them on Python 3.11 and 3.13.
  - **Verified:**
    - Reran channel, make_mock, coverage combine and analysis.
    - stretches, centrelines, coverage and mock coverage are identical (geojson metadata
      gains "region"); attribution.csv and forecast.csv are byte-identical; brief facts
      are identical except is_mundhwa is now is_hotspot.
    - The Gemini prompt for Pune is unchanged.
    - App checked in the browser at 1440x900.
  - Not done: git commit and push (user's call).

## Cut list (cut from the top when more than 20 minutes behind)
1. Random Forest -> NDVI > 0.3 rule, only if the XGBoost metric exists.
2. Dates before 2022.
3. River x time chart.
4. Marathi brief.
5. Biomass panel.

Never cut: satellite layer on the map, one honest ML metric, the ranking/dispatch output,
the demo video.
