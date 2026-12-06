# AquaSis build plan, 6 Dec 2026

Feature freeze 17:30. Submit by 17:50. Hard deadline 18:00.

## M0 Skeleton + service checks (14:05-14:25)
- Goal: folders, config and proof that every external service works. No features.
- Files: src/config.py, src/check_services.py, app.py (placeholder), requirements.txt,
  .env.example, .gitignore
- Done when: check_services.py prints PASS for Earth Engine, osmnx, Open-Meteo and Gemini.
- Fallback if late: Earth Engine auth broken -> Planetary Computer (sentinel-2-l2a, SCL
  cloud mask), same output files.
- Status: not started

## M1 Design foundation (14:25-14:40)
- Goal: theme, offline fonts, Plotly template, HTML components; an empty branded page.
- Files: static/fonts/, .streamlit/config.toml, ui/theme.py, ui/charts.py,
  ui/components.py, app.py
- Done when: no Streamlit default chrome is visible, text renders in Anek, colours match
  DESIGN.md.
- Fallback if late: system-ui font; style only tabs, selectbox and buttons.
- Status: not started

## M2 Channel mask + stretches (14:40-15:10)
- Goal: Mula-Mutha channel polygon and centreline cut into ~1 km stretches, ordered
  upstream to downstream, with approximate jurisdiction.
- Files: src/channel.py, data/processed/stretches.geojson,
  data/processed/centrelines.geojson, outputs/stretches.png
- Done when: stretches.png shows a continuous river and I have confirmed the
  PCMC / Khadki Cantonment / PMC boundaries.
- Fallback if late: main stem only (Mula to Sangam to Kharadi), no Mutha arm; buffer the
  OSM line 35 m everywhere.
- Status: not started

## M3 Labels + Random Forest + metrics (15:10-15:45)
- Goal: about 60 hand labels from image chips; an RF classifier with an honest metric.
- Files: src/label_tool.py, outputs/label_sheet_<date>.png,
  data/processed/labels_template.csv, src/classifier.py, outputs/model_metrics.json
- Done when: model_metrics.json holds RF accuracy, per-class F1, the confusion matrix, and
  the NDVI > 0.3 rule's accuracy on the same test points.
- Fallback if late: labels not done by 15:40 -> NDVI > 0.3 rule, recorded in
  model_metrics.json.
- Status: not started

## M4 Coverage time series in background + mock data (15:45-15:55)
- Goal: per-stretch coverage for every clear dry-season pass 2019-2026, newest years
  first, running in the background; mock data with the same schema so UI work continues.
- Files: src/coverage.py, data/processed/coverage_<year>.parquet,
  data/processed/coverage.parquet, outputs/coverage.log, src/make_mock.py,
  data/processed/coverage_mock.parquet
- Done when: coverage.log is advancing and coverage_mock.parquet exists.
- Fallback if late: wide_enough stretches only, split each year in halves, drop years
  before 2022.
- Status: not started

## M5 App: masthead, map, ribbon, stretch panel (15:55-16:40)
FULL SCREEN MUST EXIST BY 16:40.
- Goal: the whole first screen on mock or real data.
- Files: app.py, ui/map.py, ui/components.py, ui/charts.py, ui/theme.py
- Done when: at 1440x900 the masthead, headline, figures, map, ribbon and the Stretch and
  Sources tabs render; a map click or the stretch selectbox updates panel and ribbon.
- Fallback if late: drop the river x time chart; stretch selection by selectbox only.
- Status: not started

## M6 Attribution + XGBoost forecast wired in (16:40-17:00)
- Goal: upstream stretches that lead Mundhwa (lag, r, n) and a 2-week forecast per
  stretch, shown in the app.
- Files: src/analysis.py, data/raw/temp.parquet, outputs/attribution.csv,
  outputs/forecast.csv, outputs/model_metrics.json
- Done when: forecast MAE and persistence-baseline MAE are printed and saved; the app shows
  the ranked sources, the forecast list and bloom on stretches forecast to cross 40%.
- Fallback if late: if XGBoost doesn't beat persistence, or correlations are weak, present
  that part as exploratory.
- Status: not started

## M7 Gemini dispatch brief (17:00-17:15)
- Goal: an English + Marathi dispatch note for PMC, PCMC and Khadki Cantonment Board,
  built from cached facts.
- Files: src/brief.py, outputs/briefs.json, Dispatch tab in app.py and ui/
- Done when: the Dispatch tab shows both columns from briefs.json and Regenerate works.
- Fallback if late: English only (cut list item 4).
- Status: not started

## M8 Design QA pass (17:15-17:30), then FEATURE FREEZE
- Goal: screenshot the app, critique it against DESIGN.md, fix the top issues in ui/ only.
- Files: tools/shoot.py, outputs/qa_top.png, outputs/qa_full.png, ui/
- Done when: before and after screenshots exist and the top 8 issues are fixed.
- Fallback if late: a manual screenshot instead of Playwright; fix the top 3 issues.
- Status: not started

## M9 Final check, README, pitch, video, submit (17:30-17:50)
- Goal: ship.
- Files: README.md, pitch script, demo video
- Done when: the app runs on real coverage.parquet (no Sample data chip), no secrets in the
  repo or its history, repo pushed, video saved, submission confirmed.
- Fallback if late: submit at 17:50 with whatever exists; the video is the backup for the
  live demo.
- Status: not started

## Cut list (cut from the top when more than 20 minutes behind)
1. Random Forest -> NDVI > 0.3 rule, only if the XGBoost metric exists.
2. Dates before 2022.
3. River x time chart.
4. Marathi brief.
5. Biomass panel.

Never cut: satellite layer on the map, one honest ML metric, the ranking/dispatch output,
the demo video.
