# Project C — Jalparni Watch: tracks water hyacinth (jalparni) on Pune's Mula-Mutha river from space, shows which upstream stretch it comes from, and predicts where it will pile up next so cleaning crews go to the right place at the right time.
Jalparni Watch uses Sentinel-2 images (a new pass roughly every 5 days, 10 m pixels) to detect floating vegetation inside the Mula-Mutha river channel in Pune. A Random Forest classifier separates open water, hyacinth mats and bank vegetation. The tool then measures how much of each 1 km river stretch is covered on every clear date since 2019. A lagged-correlation analysis shows which upstream stretches "feed" the mats that pile up downstream at Mundhwa and Kharadi. This matters because the municipal bodies blame each other: PMC officials say the hyacinth grows in upstream stretches run by PCMC and the Khadki Cantonment Board, then drifts down. An XGBoost model forecasts coverage per stretch 2 weeks ahead using recent coverage and temperature. Gemini writes a weekly civic brief in English and Marathi saying which body should clear which stretch, how much wet biomass to expect, and how much biogas or compost it could make. It's local, it's in the news, and it turns a weed into a resource.

---

## 1. Why judges should care (the pitch in 4 lines)
- **Problem:** Thick hyacinth mats choke the Mula-Mutha (Holkar Bridge in March 2025; Mundhwa, Kharadi and Keshav Nagar in May 2025). They bring mosquitoes and foul smells, kill fish and hide sewage pollution.
- **Gap:** Removal is reactive and fragmented across PMC, PCMC and Khadki Cantonment. Clearing one stretch fails if the upstream source isn't cleared. There's no shared, objective record of where the weed grows.
- **Solution:** a satellite record of coverage per stretch, source attribution, a 2-week forecast, and an AI-written action brief.
- **Sustainability:** collect the hyacinth before it blooms and route it to biogas or compost. Hyacinth also signals sewage, so the map doubles as a pollution indicator.

## 2. Scope for one person in one day
**Build:**
1. Area of interest: Mula-Mutha through Pune, bbox `73.78, 18.48, 74.00, 18.62`. Focus on the wider stretches downstream of the Sangam (Mundhwa–Kharadi), where 10 m pixels work best.
2. River channel mask, cut into about 1 km stretches, each tagged with an approximate jurisdiction (PCMC / Khadki Cantonment / PMC). Label it "approximate".
3. **RF classifier**: water / floating vegetation / other, trained on about 60–90 hand-labelled points.
4. Coverage time series per stretch, all clear dry-season dates (Oct–May) from 2019 to now.
5. **Source attribution:** which upstream stretch's coverage leads Mundhwa's coverage, by how many days, and the correlation.
6. **XGBoost 2-week forecast** per stretch.
7. Streamlit app: map coloured by coverage, a date slider, a time-series chart, a "sources" panel, the forecast, and a Gemini brief.

**Slides only:** a WhatsApp alert bot, drone verification, other city lakes, sewage-outfall detection.

## 3. Data (all free)
| What | Source | Notes |
|---|---|---|
| Sentinel-2 | Earth Engine `COPERNICUS/S2_SR_HARMONIZED` + `GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED` | Backup: Planetary Computer `sentinel-2-l2a` |
| River channel | OSM `natural=water` + `water=river` polygons, optionally ∪ JRC `JRC/GSW1_4/GlobalSurfaceWater` occurrence > 20% | Check visually; the river is narrow in places |
| Temperature | Open-Meteo historical archive API (no key) | Daily mean temperature for Pune |
| Ground-truth dates | News reports (March 2025 Holkar Bridge; May 2025 Mundhwa/Kharadi) | Use them to sanity-check detections |

## 4. Method
1. **Channel mask:** OSM river polygons. If OSM only has river lines there, buffer the line by about 30–40 m and intersect with JRC water occurrence. Remove bridges and edges with a 10 m inward buffer to cut down mixed pixels.
2. **Indices per scene:** NDVI = (B8 − B4)/(B8 + B4); MNDWI = (B3 − B11)/(B3 + B11); FAI (floating algae index) if time.
3. **RF classifier:** label points on 2–3 clear dates (one with heavy mats, one clean): open water, hyacinth (bright green, NDVI high, inside the channel), other (bridges, sandbars, bank trees). Train an RF on B2, B3, B4, B8, B11, NDVI and MNDWI. Report accuracy. Fallback rule if labelling runs late: inside the channel, NDVI > 0.3 = floating vegetation.
4. **Coverage series:** for each clear scene (< 20% cloud over the area), % of channel pixels classified as hyacinth, per stretch. Save a table (date × stretch).
5. **Source attribution:** for each upstream stretch, cross-correlate its coverage series with the Mundhwa stretch at lags of 0–30 days (resample to 5-day steps, interpolate short gaps). Report the best lag and correlation. Present it carefully: "upstream stretch X typically leads Mundhwa by about N days (r = …)". It shows association, not proof.
6. **Forecast (XGBoost):** target = coverage 10–15 days ahead. Features: current coverage, coverage 5 and 10 days earlier, upstream-neighbour coverage, 14-day mean temperature, day of year. Split by time (train ≤ 2024, test 2025–26). Report MAE against a "no change" baseline. Beating the baseline is the claim.
7. **Biomass estimate:** covered area (m²) × `WET_KG_PER_M2` (an editable assumption; have Claude Code find a published figure and cite it) → tonnes, then biogas potential with a cited factor (also editable).

## 5. Demo flow (2 minutes)
1. Pune map → river stretches coloured by coverage on the latest clear date.
2. Drag the date slider to May 2025 → Mundhwa turns red, matching the news photo you show next to it.
3. "Sources" panel: "Mundhwa's peaks follow upstream stretch X by about N days" → the coordination argument for PMC/PCMC.
4. Forecast: "In 2 weeks, stretch Y is expected to reach 60% coverage → clear it now: about Z tonnes → biogas for a community kitchen".
5. Gemini brief in Marathi + English.

## 6. Risks and fallbacks
- **Narrow channel, mixed pixels →** limit the analysis to wide stretches and say so. It still covers the problem areas in the news.
- **Too few clear dates in the monsoon →** use dry-season dates only. The hyacinth peaks in Mar–May anyway.
- **Weak correlations →** show the coverage map and forecast anyway and present attribution as "exploratory".
- **Can't tell hyacinth from other floating plants →** call it "floating vegetation (mostly water hyacinth)".

## 7. Setup prompt for Claude Code (paste after CLAUDE.md and PLAN.md exist)
```
Read @CLAUDE.md, @PLAN.md and @C_Jalparni_Watch.md. We are building Jalparni Watch today, solo, hard deadline 5:00 PM.

Task now: project skeleton + prove services work. No features yet.

1. Create:
   jalparni/
     data/raw/  data/processed/  outputs/
     src/config.py  (bbox 73.78,18.48,74.00,18.62; years 2019–2026; dry-season months Oct–May; cloud threshold 20%; editable assumptions WET_KG_PER_M2=None, BIOGAS_M3_PER_T=None; keys from .env)
     src/check_services.py
     app.py (Streamlit title + folium map centred on Pune's Sangam bridge area)
     requirements.txt  .env.example  .gitignore
2. requirements: earthengine-api, geemap, streamlit, streamlit-folium, folium, geopandas, shapely, numpy, pandas, scikit-learn, xgboost, requests, osmnx, python-dotenv, google-genai, plotly.
3. check_services.py tests, with PASS/FAIL + error: Earth Engine init (EE_PROJECT) and the count of Sentinel-2 scenes over the bbox in March 2025 with <20% cloud; an osmnx download of river polygons (natural=water, water=river) and waterway=river lines in the bbox, printing how many of each; an Open-Meteo archive call for Pune daily mean temperature for March 2025; a Gemini "Say OK" with GEMINI_MODEL.
4. Create a venv, install, run, show output. On failure, one-line fix instruction, then stop.
5. git init, commit "skeleton + service checks".
Minimal: no DB, no auth, no Docker.
```

## 8. Prompts for the main build steps (/clear between steps)
**Step 1 — Channel mask + stretches**
```
Write src/channel.py: build the Mula-Mutha channel polygon in the bbox from OSM river polygons; if a stretch only has a river line, buffer it by 35 m. Intersect with JRC GSW occurrence > 20% where that helps. Shrink inward by 10 m. Split the channel along the river centreline into ~1 km stretches with ids ordered upstream→downstream. Add a column 'jurisdiction' with my approximate labels (PCMC / Khadki Cantonment / PMC). Ask me for the boundary points if you can't infer them, and default everything to "unassigned". Save data/processed/stretches.geojson and render a quick PNG to outputs/stretches.png so I can eyeball it.
```
**Step 2 — Labelling helper + RF**
```
Write src/label_tool.py that opens a geemap/folium map of a chosen Sentinel-2 date (true colour + NDVI) over the channel and lets me save labelled points (water / hyacinth / other) to data/processed/labels.geojson. If interactive drawing is too fiddly in this environment, instead generate 150 candidate pixels inside the channel and save a contact sheet PNG with numbered points so I can type labels into a CSV. Then write src/classifier.py: train an Earth Engine smileRandomForest on bands B2,B3,B4,B8,B11 + NDVI + MNDWI, print accuracy/confusion matrix, save outputs/model_metrics.json. Include the NDVI>0.3 fallback rule as a function.
```
**Step 3 — Coverage time series**
```
Write src/coverage.py: for every dry-season Sentinel-2 scene 2019–2026 with <20% cloud over the bbox, classify the channel and compute % hyacinth per stretch with reduceRegions at 10 m. Batch it efficiently (map over the collection server-side, one getInfo per year). Cache to data/processed/coverage.parquet (date, stretch_id, pct, valid_pixel_frac); drop rows with valid_pixel_frac < 0.6. Print the number of usable dates per year and the top 10 (date, stretch) by coverage. Check whether March 2025 near Holkar Bridge and May 2025 near Mundhwa show high coverage, and report what you find.
```
**Step 4 — Source attribution + forecast**
```
Write src/analysis.py: (a) resample each stretch's series to 5-day steps (interpolate gaps ≤15 days only); for every upstream stretch compute the lagged correlation with the Mundhwa stretch at lags 0–30 days; save outputs/attribution.csv and print the top 5. (b) XGBoost forecast of coverage ~10–15 days ahead with features from section 4.6, temperature from Open-Meteo (cache it), train ≤2024, test 2025–26; print MAE vs the persistence baseline; save the forecast for the next step to outputs/forecast.csv and metrics to outputs/model_metrics.json.
```
**Step 5 — Streamlit app**
```
Build app.py (offline; reads only data/processed + outputs): map of stretches coloured by % coverage for the date chosen on a slider; click a stretch → plotly time series + forecast point; "Sources" panel listing upstream leaders (lag, r) with the plain-language caveat "association, not proof"; "Biomass" panel converting covered area to tonnes and biogas using editable sidebar assumptions; "Model" expander with metrics. Run it and tell me what to check.
```
**Step 6 — Gemini civic brief**
```
Write src/brief.py: build a JSON of facts (top 5 stretches by forecast, their jurisdiction, current %, forecast %, estimated tonnes, leading upstream stretch) and ask Gemini (GEMINI_MODEL) for a weekly action brief: which body should clear which stretch first and why, in English, then in Marathi. Only the provided numbers. Cache to outputs/briefs.json and show it in the app with a Regenerate button.
```

## Sources (for your slides)
- PMC blames upstream PCMC/Khadki stretches (Free Press Journal): https://www.freepressjournal.in/pune/pune-water-hyacinth-chokes-mula-mutha-river-at-mundhwa-civic-bodies-trade-blame
- Mundhwa/Kharadi/Keshav Nagar mats, May 2025 (Punekar News): https://www.punekarnews.in/?p=206548
- Holkar Bridge, March 2025 (Drishti): https://www.drishtiias.com/state-pcs-current-affairs/water-hyacinth-in-maharashtra
- PMC hyacinth tender protest, Aug 2026: https://www.freepressjournal.in/pune/pune-ncp-sp-demands-scrapping-of-pmcs-water-hyacinth-tender-supriya-sule-targets-govt-over-potholes
