# AquaSis — Claude Code Prompt Pack

Dec 6, 2026 · @Ayush

## How to use this pack

Submission closes at 6:00 PM, so this plan works back from it: feature freeze at 5:30 PM, submit by 5:50 PM. Paste the prompts in order, one per milestone, and type `/clear` after each commit. If you already finished a step this morning, skip that prompt.

- Make one folder, `~/hackathon/aquasis/`, and put `AquaSis.md`, the build guide and your `.env` in it. Open Claude Code there with `claude`.
- Prompts 1, 4, 8 and 9 go in **plan mode** (Shift+Tab until it says plan). Read the plan, say "go", switch to **accept edits** and let it build. All other prompts go straight in accept-edits mode.
- From Prompt 4 on, keep `streamlit run app.py` running in a second terminal tab and refresh the browser after each change. When something looks off, paste a screenshot into Claude Code (Ctrl+V; Mac iTerm2 Cmd+V; Windows Alt+V).
- Every prompt already starts by pointing Claude at `CLAUDE.md`, `PLAN.md` and `DESIGN.md`, so a fresh `/clear` loses nothing.
- Ask a mentor for feedback around 4:40 PM, when the first full screen exists.

| Time | Prompt | Checkpoint |
| --- | --- | --- |
| 13:50–14:05 | 1 Kickoff, 2 Design system | CLAUDE.md, PLAN.md, DESIGN.md committed |
| 14:05–14:25 | 3 Skeleton + service checks | 4× PASS |
| 14:25–14:40 | 4 Design foundation | Branded empty page in the browser |
| 14:40–15:10 | 5 Channel + stretches | outputs/stretches.png looks right |
| 15:10–15:45 | 6 Labels + Random Forest | outputs/model\_metrics.json |
| 15:45–15:55 | 7 Coverage job (background) + mock | Job running, mock file exists |
| 15:55–16:40 | 8 App shell + map, 9 Ribbon + panels | Full screen on mock or real data |
| 16:40–17:00 | 10 Attribution + forecast | MAE vs baseline printed, app shows it |
| 17:00–17:15 | 11 Dispatch brief | English + Marathi note in the app |
| 17:15–17:30 | 12 Design QA | Before/after screenshots |
| 17:30 | **Feature freeze** | No new features after this |
| 17:30–17:50 | 13–15 Final check, README, pitch, video | Repo pushed, video saved |
| 17:50 | **Submit** | Confirmation received |

If you fall more than 20 minutes behind any checkpoint, cut the next item on the cut list at the end of this doc. Don't move the freeze.

## Design direction

AquaSis should look like an instrument Pune's water department paid a good studio to build. Every visual choice comes from the river, which is why it won't read as a template.

- **Palette, "silt and chlorophyll".** A cool silt-grey page (#E7EAE4), basalt ink (#22282A), the grey-teal of the real Mula-Mutha for water (#5E7F86), and a five-step chlorophyll ramp for coverage. One more colour, hyacinth-flower violet (#6B5B9A), marks only the stretches forecast to cross the action line.
- **Pitch line that comes with it:** "Violet is the flower. When a stretch turns violet, it is about to bloom and seed, so clear it now."
- **Type.** Anek Latin and Anek Devanagari, by the Indian foundry Ek Type. One family covers English and Marathi. Condensed widths for figures, wide for the wordmark.
- **Mark.** The Sangam: two strokes (Mula and Mutha) joining into one.
- **Signature element.** The river ribbon: every 1 km stretch from upstream to downstream in one strip, with PCMC, Khadki Cantonment and PMC brackets underneath. It shows the blame-game problem in one glance.
- **Hero.** One plain sentence about the latest satellite pass, not a row of big-number cards.
- **Left out on purpose:** emoji, gradients, glass effects, drop shadows, identical rounded cards, purple-blue SaaS colours, Streamlit's default header and sidebar, default Plotly colours, rainbow colour maps, all-caps labels, "AI-powered" badges.

First screen at 1440×900:

```text
+----------------------------------------------------------------------+
| [Sangam] AquaSis   Mula-Mutha river observatory, Pune   [12 Nov 2026]|
|                                                                      |
| On 12 Nov 2026, floating vegetation covered 14% of the channel.      |
| 4 stretches are forecast to cross the 40% action line in two weeks.  |
| 14%  covered     4 of 31 past line     +9 pts in 14 days     41 t    |
+-----------------------------------------+----------------------------+
|                                         | Stretch  Sources  Forecast |
|        MAP: river drawn as thick        | Dispatch                   |
|        lines, coloured by coverage      | MM-17, Mundhwa     [PMC]   |
|                                         | 38% covered, about 2.1 ha  |
|                                         | [coverage chart + forecast]|
+-----------------------------------------+----------------------------+
| The river, upstream to downstream                                    |
| [][][][][][][]^[][][][][][][][][][][][][][][][][][][][][][]         |
| |---- PCMC ----|-- Khadki --|------------- PMC ---------------|       |
+----------------------------------------------------------------------+
```

## Prompt 1 — Kickoff: CLAUDE.md + PLAN.md

Plan mode. This replaces the guide's Part 2 prompt, with the times, name and design rule changed for this afternoon.

```text
I'm a solo hackathon participant (theme: AI for Social Impact and Sustainability; must use satellite data + AI/ML). Feature freeze 5:30 PM, submit by 5:50 PM (hard deadline 6:00). I'm new to Claude Code.

Project: AquaSis, a river observatory for Pune's Mula-Mutha. It detects floating vegetation (mostly water hyacinth, "jalparni") in Sentinel-2 images, measures coverage per ~1 km stretch since 2019, shows which upstream stretches feed the mats at Mundhwa/Kharadi, forecasts coverage 2 weeks ahead, and writes a dispatch brief (English + Marathi) telling PMC, PCMC and Khadki Cantonment which stretch to clear first and how much biomass to expect. Read @AquaSis.md carefully: scope, data, method (section 4), demo flow (section 5), fallbacks (section 6). Wherever it says "Jalparni Watch", the product name is AquaSis.

Create two files and nothing else (no code yet):

1. CLAUDE.md, standing instructions, under 90 lines:
   - Goal (one paragraph) and the 2-minute demo story from section 5.
   - Stack: Python 3.11, earthengine-api + geemap, osmnx, scikit-learn, xgboost, Streamlit + streamlit-folium + folium, plotly, google-genai. Keys from .env: EE_PROJECT, GEMINI_API_KEY, GEMINI_MODEL. FIRMS is not used.
   - Layout: data/raw, data/processed, outputs, src/ (pipeline scripts), ui/ (theme.py, components.py, charts.py, map.py), static/fonts, .streamlit/config.toml, app.py.
   - Hard rules: simplest thing that works; no database, auth or Docker; each pipeline step is one script that caches its output to disk; app.py reads only data/processed and outputs and runs fully offline (no Earth Engine or Gemini calls at render time, except an explicit Regenerate button); never print or commit secrets; shrink area or scale when Earth Engine is slow; label assumptions in the UI; after each working step update PLAN.md and commit.
   - Design rule: all UI follows DESIGN.md (written next). Never use Streamlit or Plotly defaults for colour, font or chrome. No emoji anywhere in the UI. UI code lives in ui/, not inline in app.py.
   - "When stuck after 2 attempts, stop and propose the fallback from section 6 of @AquaSis.md."

2. PLAN.md, milestones with time boxes:
   M0 skeleton + service checks (14:05-14:25)
   M1 design foundation: theme, fonts, chart template, components (14:25-14:40)
   M2 channel mask + stretches (14:40-15:10)
   M3 labels + Random Forest + metrics (15:10-15:45)
   M4 coverage time series running in background + mock data (15:45-15:55)
   M5 app: masthead, map, ribbon, stretch panel (15:55-16:40)  <- full screen must exist by 16:40
   M6 attribution + XGBoost forecast wired in (16:40-17:00)
   M7 Gemini dispatch brief (17:00-17:15)
   M8 design QA pass (17:15-17:30), then FEATURE FREEZE
   M9 final check, README, pitch, video, submit (17:30-17:50)
   For each: goal, files, a "Done when" test, the fallback if late, and a Status line. I will paste my own prompt for each milestone, so don't copy the step prompts from @AquaSis.md.
   End with this cut list, in order: (1) Random Forest -> NDVI>0.3 rule, only if the XGBoost metric exists; (2) dates before 2022; (3) river x time chart; (4) Marathi brief; (5) biomass panel. Never cut: satellite layer on the map, one honest ML metric, the ranking/dispatch output, the demo video.

Show me both files for approval before writing them.
```

After you approve: switch to accept edits and say `write them, then git init and commit with message "plan"`.

## Prompt 2 — DESIGN.md design system

Accept edits. This is the most important prompt for the jury: it writes the visual rules into the repo, so every later step follows them without you repeating anything.

```text
Read @CLAUDE.md. Write DESIGN.md, the design system every UI change today must follow. Write it from this spec exactly; tighten wording but add no new colours, fonts or ideas.

# AquaSis design system
Character: a precise river instrument for Pune's civic engineers. Calm, factual, local. It should look commissioned by a city water department from a good design studio.

## Colour ("silt and chlorophyll")
- ground #E7EAE4 (page), panel #F3F5F0 (raised surfaces), well #DDE2DA (inset, inactive)
- ink #22282A (text), ink-2 #5B6663 (secondary), ink-3 #8D9792 (captions, axes)
- rule #C9D0CA (only where a division carries meaning)
- river #5E7F86 (water, stretches without data, map river base)
- coverage ramp: 0-5% #D3DDC6, 5-15% #A8C07E, 15-30% #74A047, 30-50% #47782A, >50% #2A4F1C
- bloom #6B5B9A (hyacinth flower). ONLY for stretches forecast to cross the 40% action line and their matching text. Never decorative.
- No other colours. No gradients. No pure black or white.

## Type
- One family: Anek Latin (variable, wdth 75-125, wght 100-800) + Anek Devanagari for Marathi. Fallback system-ui.
- Scale (px): 12, 13, 15, 18, 22, 30, 44. Body 15/1.5. Max line length 72ch.
- Figures: tabular-nums; large figures at wdth 75, weight 600.
- Wordmark "AquaSis": wdth 125, weight 500, letter-spacing -0.01em.
- Labels: sentence case, 13px, weight 500, ink-2. Never all caps, never monospace, no small labels above headings.
- Numbers inside sentences: one weight step heavier than the text, same colour.

## Shape and space
- Spacing 4, 8, 12, 16, 24, 32, 48. Page side margin 32.
- Radius by hierarchy: map 12, panels 8, inputs 6, chips 999. No shadows. Separate surfaces by tone (ground vs panel), not borders.
- Everything left-aligned. No centred hero.

## Mark
The Sangam: two 2px strokes (Mula from upper left, Mutha from lower left) meet and continue right as one 3px stroke; ink; 24px tall; inline SVG. Also the favicon.

## Layout (1440x900, wide)
- Masthead 56px: mark + wordmark + "Mula-Mutha river observatory, Pune"; right side: clear-pass date selector.
- Headline: one live sentence (22-30px) about the selected pass, then 4 figures in a row (no cards, no borders).
- Main: map 7/12 left; panel 5/12 right with tabs Stretch, Sources, Forecast, Dispatch.
- Ribbon: full width (signature, below).
- Footer: data sources, method note, "Jurisdiction boundaries are approximate.", build date.
- The first screen must show masthead, headline, figures and the top of the map without scrolling.

## Signature: the river ribbon
Full-width inline SVG: every stretch upstream (left) to downstream (right) as one cell, width proportional to length, coverage-ramp fill, 28px tall, 2px gaps. A small Sangam mark where Mula meets Mutha. Selected stretch: 2px ink outline. Forecast-to-cross stretches: a 4px bloom bar above the cell. Under it, thin brackets labelled PCMC, Khadki Cantonment, PMC. Hover: "MM-17 Mundhwa, 38% on 12 Nov 2026".

## Map
CartoDB Positron (no labels) basemap. Stretches as centreline polylines, weight 7, round caps, ramp colour; selected stretch has an ink underlay of weight 11. Own place labels (Aundh, Dapodi, Sangam, Koregaon Park, Mundhwa, Kharadi) as small ink-2 text DivIcons. Zoom control bottom-right. No pins, no popup tables.

## Charts (Plotly template "aquasis")
Transparent background; Anek 12px ink-3 ticks; no gridlines except faint horizontal well-colour; no chart titles (the panel heading is the title); observations as 4px ink dots joined only across gaps of 15 days or less; forecast as a dashed bloom line with a light bloom band; legend off unless 2+ series; mode bar off.

## Voice
Plain civic English, sentence case, active verbs, units always ("38% of channel", "about 41 t wet"), dates like "12 Nov 2026". No exclamation marks, no "AI-powered", no "insights", no "Welcome". Empty states say what to run or do next. Assumed numbers carry the word "assumption" next to them.

## Never
Emoji; icon-pack icons; gradients; glass effects; drop shadows; identical rounded cards; purple or blue SaaS palette; default Streamlit header, menu, footer or sidebar; default st.metric look; st.balloons; default Plotly colours; rainbow, jet or viridis colour maps; all-caps or monospace labels; strings of items joined by middle dots; arrows in button text; placeholder text.

Then commit with message "design system".
```

## Prompt 3 — Skeleton + service checks

Accept edits. Done when all four services print PASS. If Earth Engine fails, use the Planetary Computer rescue prompt near the end of this doc.

```text
Read @CLAUDE.md, @PLAN.md and @AquaSis.md. Milestone M0: project skeleton + prove every service works. No features yet.

1. Create:
   data/raw/  data/processed/  outputs/  static/fonts/  ui/  src/
   src/config.py: BBOX = (73.78, 18.48, 74.00, 18.62); YEARS 2019-2026; DRY_MONTHS = [10,11,12,1,2,3,4,5]; CLOUD_MAX = 20; ACTION_LINE = 0.40; editable assumptions WET_KG_PER_M2 = None and BIOGAS_M3_PER_T = None (filled later with cited values); all paths; keys loaded from .env with python-dotenv.
   src/check_services.py
   app.py: placeholder only: st.set_page_config(layout="wide", page_title="AquaSis | Mula-Mutha river observatory") and one line of text.
   requirements.txt, .env.example (key names only), .gitignore (.env, .venv, data/raw, __pycache__).
2. requirements: earthengine-api, geemap, streamlit (latest), streamlit-folium, folium, geopandas, shapely, numpy, pandas, pyarrow, scikit-learn, xgboost, requests, osmnx, python-dotenv, google-genai, plotly, matplotlib.
3. check_services.py prints PASS/FAIL + the error for each:
   a. Earth Engine init with EE_PROJECT, and the count of COPERNICUS/S2_SR_HARMONIZED scenes over BBOX in March 2025 with CLOUDY_PIXEL_PERCENTAGE < 20.
   b. osmnx: river polygons (natural=water + water=river) and waterway=river lines in BBOX; print the count of each and the river names found.
   c. Open-Meteo archive: Pune daily mean temperature for March 2025; print the first 3 values.
   d. Gemini: "Say OK" with GEMINI_MODEL via google-genai.
4. Create a .venv, install, run check_services.py, show me the output. On any FAIL give me a one-line fix and stop.
5. Print the installed Streamlit version (needed for theming next).
6. git init if needed; commit "skeleton + service checks".
Minimal: no DB, no auth, no Docker, no classes.
```

## Prompt 4 — Design foundation

Plan mode first. The fonts are downloaded into the project, not loaded from a CDN, so the app still looks right on bad venue Wi-Fi. When it's done, paste a screenshot of the empty branded page and ask for fixes before you move on.

```text
Read @CLAUDE.md, @PLAN.md and @DESIGN.md. Milestone M1: design foundation. Plan first, then build. No data features yet.

1. Fonts (offline): download the variable TTFs for Anek Latin and Anek Devanagari from the google/fonts GitHub repo (folders ofl/aneklatin and ofl/anekdevanagari) into static/fonts/, with their OFL.txt. If the download fails, tell me and fall back to system-ui. Never use a font CDN.
2. .streamlit/config.toml: server.enableStaticServing = true; client.toolbarMode = "minimal"; [theme] base "light", backgroundColor = ground, secondaryBackgroundColor = panel, textColor = ink, primaryColor = ink (widgets stay quiet). If the installed Streamlit supports theme font settings or fontFaces, register Anek there from app/static/fonts; otherwise do it in CSS.
3. ui/theme.py: tokens as Python constants (exact hex from DESIGN.md) and inject_css(), called once at the top of app.py. It must:
   - declare @font-face for both fonts from /app/static/fonts/; body uses Anek Latin; a .mr class uses Anek Devanagari for Marathi;
   - hide Streamlit chrome: header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer, the sidebar and its collapse control;
   - set the main block container to max-width 1440px, padding 0 32px 48px;
   - restyle tabs as quiet text tabs (ink-2; selected = ink with a 2px ink underline), and selectbox, slider, buttons, popover and expander per DESIGN.md (radius 6, no shadows, visible ink focus ring);
   - use [data-testid=...] selectors only, never generated class names (st-emotion-cache-*), so it survives Streamlit updates.
4. ui/charts.py: register the Plotly template "aquasis" exactly as DESIGN.md "Charts" says and make it the default; fig_config() returns {"displayModeBar": False}.
5. ui/components.py: small functions returning HTML strings, rendered with st.html (or st.markdown with unsafe_allow_html if st.html is missing):
   - sangam_mark(size): inline SVG per DESIGN.md "Mark"; also save static/favicon.svg and a 64px PNG used as page_icon;
   - masthead(date_label, sample=False), headline(sentence), figure_row(items as (label, value, unit, note)), panel_heading(text), chip(text, kind) with kind in neutral / bloom / sample, empty_state(text), footer(sources).
6. app.py: render the masthead, the headline "Waiting for the first clear pass.", a figure row of four em-dash values, an empty 7/12 + 5/12 grid with the four right-hand tabs, and the footer. Start `streamlit run app.py` in the background and tell me the URL.
Done when: no Streamlit default chrome is visible, the text is in Anek, and the colours match DESIGN.md. I'll paste a screenshot for review. Commit "design foundation".
```

## Prompt 5 — Channel mask + stretches

Accept edits. Open `outputs/stretches.png` yourself and check that the river looks continuous before you go on. This step also saves centrelines, because a 40 m river drawn as a polygon is an invisible sliver on a city map, while thick lines read well.

```text
Read @CLAUDE.md, @PLAN.md and section 4.1 of @AquaSis.md. Milestone M2: channel mask + stretches.

Write src/channel.py:
1. Build the Mula-Mutha channel polygon inside BBOX from OSM river polygons (natural=water + water=river). Where only a waterway=river line exists, buffer it 35 m (work in EPSG:32643). Intersect with JRC/GSW1_4/GlobalSurfaceWater occurrence > 20% only where that improves the shape. Shrink inward 10 m to cut bank and bridge mixed pixels.
2. Build one upstream-to-downstream centreline: the Mula arm from the west to the Sangam, then the Mula-Mutha east to Kharadi. Include the Mutha arm only if it merges cleanly.
3. Split into ~1 km stretches. For each: stretch_id "MM-01"... ordered upstream to downstream; length_m; channel area_m2; the centreline segment (for the map and ribbon); the channel polygon piece (for Earth Engine); place = nearest OSM place=suburb/neighbourhood name; jurisdiction = "unassigned"; is_sangam on the stretch where the rivers meet; wide_enough = mean channel width >= 40 m.
4. Jurisdiction: propose PCMC / Khadki Cantonment / PMC boundary stretch ids from the place names, show me the list, and wait for my confirmation. Mark the column as approximate in the file metadata.
5. Save data/processed/stretches.geojson (polygons) and data/processed/centrelines.geojson (lines, same ids). Render outputs/stretches.png with matplotlib in DESIGN.md colours (ground background, river colour, ids labelled in ink-2).
Print the number of stretches, how many are wide_enough, and total channel area in km2. Commit "channel + stretches".
```

## Prompt 6 — Labelling + Random Forest

Accept edits. You will label about 60 points by looking at numbered image chips and typing a word into a CSV. Give it 15 minutes, no more. Then reply `labels done`.

```text
Read @CLAUDE.md, @PLAN.md and sections 4.2-4.3 of @AquaSis.md. Milestone M3: labels + Random Forest. Time box 35 minutes including my labelling.

1. src/label_tool.py (fast path, no interactive drawing): pick two clear Sentinel-2 dates over the channel (Cloud Score+ masked, <20% cloud): one with heavy mats (try May 2025 near Mundhwa or March 2025 near Holkar Bridge) and one clean (Nov-Dec). Sample 90 candidate pixels inside the channel across both dates, stratified so about a third are high-NDVI. Save outputs/label_sheet_<date>.png per date: a grid of numbered 200x200 m true-colour chips with the target pixel marked by a small ink crosshair, on the ground colour. Write data/processed/labels_template.csv (point_id, date, lon, lat, label) with label empty. Tell me to fill label with water / hyacinth / other, then stop until I say "labels done".
2. After "labels done": src/classifier.py trains ee.Classifier.smileRandomForest(100) on B2, B3, B4, B8, B11 + NDVI + MNDWI with a 70/30 stratified split. Print overall accuracy, per-class F1 and the confusion matrix. Save outputs/model_metrics.json as {"rf": {...}}. Include ndvi_rule(image) = channel AND NDVI > 0.3 as the fallback, and report its accuracy on the same test points so the comparison is honest.
3. If labelling isn't finished by 15:40, use ndvi_rule as the classifier, say so in model_metrics.json, and move on.
Commit "classifier".
```

## Prompt 7 — Coverage time series (background) + mock

Accept edits. This is the slowest job of the day, so it runs in the background while you build the UI on sample data with the same columns. The app labels that data "Sample data" in the masthead, so nothing fake is ever shown as real. Swap to real data as soon as the job finishes, and before you record the video.

```text
Read @CLAUDE.md, @PLAN.md and section 4.4 of @AquaSis.md. Milestone M4: coverage time series. Run it in the background and keep me unblocked.

1. src/coverage.py: for every dry-season (Oct-May) Sentinel-2 scene 2019-2026 over BBOX with <20% cloud, mask clouds with Cloud Score+ (cs_cdf >= 0.6), classify the channel with the trained RF (or ndvi_rule if model_metrics.json says so), and with reduceRegions at 10 m compute per stretch: pct, valid_pixel_frac, floating_m2. Map over the collection server-side; one getInfo per year. Process years newest first (2026, 2025, ...) so the demo years land first. Save each year to data/processed/coverage_<year>.parquet as it finishes, then concatenate into data/processed/coverage.parquet (date, stretch_id, pct, valid_pixel_frac, floating_m2). Drop rows with valid_pixel_frac < 0.6. Log progress to outputs/coverage.log.
2. Start it in the background now and tell me the one command to check progress.
3. While it runs, write src/make_mock.py: data/processed/coverage_mock.parquet with the identical schema for the real stretch ids, plausible dry-season curves peaking Mar-May with a ~10-day downstream drift. The app loads coverage.parquet if it exists, else the mock, and shows a "Sample data" chip in the masthead when it uses the mock. Never mix the two.
4. When the job finishes: print usable dates per year, the top 10 (date, stretch) by pct, and whether March 2025 near Holkar Bridge and May 2025 near Mundhwa show high coverage. Report honestly whatever you find.
Commit "coverage pipeline + mock".
```

## Prompt 8 — App shell, headline, map

Plan mode first, and type `/clear` before you paste it. Once it runs, paste a screenshot and say "compare this to DESIGN.md and fix the three biggest differences".

```text
Read @CLAUDE.md, @PLAN.md, @DESIGN.md and the ui/ folder. Milestone M5, part 1: masthead, headline, figures, map. Plan first. Use only ui/ components and theme tokens; add new pieces to ui/ instead of writing CSS in app.py.

1. Data loading with st.cache_data: stretches + centrelines geojson, coverage (real or mock), and any outputs/*.json or *.csv that exist. A missing file shows a calm empty state naming the script to run.
2. Masthead: Sangam mark, AquaSis wordmark, "Mula-Mutha river observatory, Pune"; on the right a clear-pass selector (selectbox of dates shown as "12 Nov 2026", newest first) and the "Sample data" chip when the mock is in use.
3. Headline sentence built from the data for the selected date, e.g. "On 12 Nov 2026, floating vegetation covered 14% of the measured channel. 4 stretches are forecast to cross the 40% action line within two weeks." If no forecast exists yet, stop after the first sentence.
4. Figure row of four: Channel covered (% of measured channel); Stretches past the action line (n of N); Expected in 14 days (shows an em dash until the forecast exists); Recoverable biomass (t wet, marked "assumption" until WET_KG_PER_M2 is set).
5. ui/map.py, build_map(selected_date, selected_id): folium exactly as DESIGN.md "Map" says. Positron no-labels tiles; centrelines coloured by the coverage ramp for that date (river colour where there's no valid data); the selected stretch on an ink underlay; own place labels as DivIcons; zoom bottom-right; fit to the river. Render with st_folium(height=560, returned_objects=["last_object_clicked"]) so panning doesn't rerun the app, and map a click to the nearest stretch id. Wrap the map in the 12px-radius container.
6. Keep the selected stretch in st.session_state; the default is the stretch with the highest coverage on the selected date.
Run it and tell me what to check. Commit "app shell + map".
```

## Prompt 9 — River ribbon, stretch panel, river × time chart

Plan mode first. The ribbon is the element judges will remember, so if it comes out flat, paste a screenshot and use the "ribbon looks generic" rescue prompt.

```text
Read @CLAUDE.md, @PLAN.md, @DESIGN.md, app.py and ui/. Milestone M5, part 2: the signature ribbon and the right-hand panel. Plan first.

1. ui/components.py, river_ribbon(stretches, coverage_for_date, selected_id, forecast_ids): build the inline SVG exactly as DESIGN.md "Signature" says (cell widths proportional to length, ramp fill, 2px gaps, Sangam mark at the confluence, ink outline on the selected cell, bloom bar above forecast-to-cross cells, jurisdiction brackets with labels, a <title> tooltip per cell). Responsive with viewBox and width 100%. Render it full width under the map/panel row with the heading "The river, upstream to downstream" and one caption line: "Each cell is about 1 km of channel. Colour shows floating vegetation on the selected pass."
2. Under the ribbon, a selectbox "Stretch" (options like "MM-17 Mundhwa") synced with session_state, so judges can pick a stretch without clicking the map.
3. Tab "Stretch": panel heading "MM-17, Mundhwa" with a jurisdiction chip; one sentence ("38% covered on 12 Nov 2026, about 2.1 ha of floating mat."); a Plotly chart of that stretch's coverage over all clear passes with the aquasis template: dots per observation, joined only across gaps of 15 days or less; faint well-coloured bands for dry seasons; a dashed ink-3 line at 40% labelled "Action line"; height 260.
4. Tab "Sources": a river x time chart. Plotly heatmap, stretches upstream to downstream on x, clear-pass dates on y (newest at top), ramp colours, gaps left in the ground colour. Caption: "Diagonal bands are mats drifting downstream." Leave room underneath for the attribution list (next milestone).
5. Tabs "Forecast" and "Dispatch": empty states naming the script that fills them.
6. Biomass: an "Assumptions" st.popover in the Stretch tab with number inputs for WET_KG_PER_M2 and BIOGAS_M3_PER_T, each with its citation, feeding the biomass figure. Look up a published wet-biomass-per-m2 figure for water hyacinth mats and a biogas yield per tonne, and cite both in src/config.py comments and in the popover.
Run it and tell me what to check. Commit "ribbon + panels".
```

## Prompt 10 — Source attribution + XGBoost forecast

Accept edits, after `/clear`. This needs the real coverage file. If the background job is still running, the prompt has Claude report progress first. Beating the "no change" baseline is your honest ML claim, so write the two numbers down for the pitch.

```text
Read @CLAUDE.md, @PLAN.md, @DESIGN.md and sections 4.5-4.6 of @AquaSis.md. Milestone M6. Use the real data/processed/coverage.parquet; if the job is still running, show me its progress and use the years finished so far.

Write src/analysis.py:
(a) Attribution: resample each stretch to 5-day steps within each dry season (interpolate gaps of 15 days or less, never across seasons). Target = the Mundhwa stretch (find it by place; ask me if ambiguous). For every upstream stretch compute Pearson r at lags 0, 5, ..., 30 days; keep the best lag, r and n overlapping points. Save outputs/attribution.csv; print the top 5.
(b) Forecast: XGBoost regressor; target = coverage 10-15 days ahead (nearest observation in that window). Features: current pct, pct 5 and 10 days earlier, upstream-neighbour pct, 14-day mean temperature (Open-Meteo, cached to data/raw/temp.parquet), day of year. Train on dates up to 2024-12-31, test on 2025-26. Print MAE vs the persistence baseline ("no change") and save both under "forecast" in outputs/model_metrics.json. Then refit on all data and write outputs/forecast.csv (stretch_id, base_date, forecast_date, pct_forecast, crosses_action_line). If XGBoost doesn't beat persistence, say so plainly; we'll present it as exploratory.

Wire it into the app, following DESIGN.md:
- Sources tab, under the river x time chart: the caveat in ink-2, "Association, not proof. Use it to coordinate clearing, not to assign blame.", then a ranked list headed "Upstream stretches that lead Mundhwa", rows like "MM-06 Dapodi (PCMC) leads by about 10 days, r = 0.62, n = 41".
- Forecast tab: the top 5 stretches by forecast pct, each showing current % and % in 14 days, with a bloom chip on those crossing 40%. The Stretch chart gets the dashed bloom forecast point and band.
- The ribbon and headline pick up forecast_ids and the "Expected in 14 days" figure.
- A "Model" expander at the bottom of the Forecast tab: RF accuracy + F1, forecast MAE vs persistence, train/test split, limitations.
Run it, show me the printed metrics, commit "attribution + forecast".
```

## Prompt 11 — Gemini dispatch brief (English + Marathi)

Accept edits. The brief is laid out like a municipal dispatch note, not a chat bubble, which is a big part of why it won't read as an AI demo. Ask a Marathi-speaking friend or mentor to glance at the Marathi before judging.

```text
Read @CLAUDE.md, @PLAN.md and @DESIGN.md. Milestone M7: dispatch brief.

1. src/brief.py: build a facts JSON for the latest pass: the top 5 stretches by forecast pct with stretch_id, place, jurisdiction, current pct, forecast pct, forecast date, estimated wet tonnes and biogas m3 (from the assumptions), and the leading upstream stretch from attribution.csv. Call Gemini (GEMINI_MODEL, google-genai) with this system instruction: "You write weekly dispatch notes for municipal river-cleaning crews in Pune. Use only the numbers given. Plain and specific, no hype, no emoji, no markdown. For each body (PMC, PCMC, Khadki Cantonment Board) say which stretch to clear first, by when, the expected tonnes, and why (forecast or upstream source). End with one line on sending the biomass to biogas or compost." Request strict JSON: {"en": {"summary": str, "actions": [{"body", "stretch", "by", "tonnes", "reason"}]}, "mr": {same keys, in Marathi}}. Validate it and retry once on failure. Cache to outputs/briefs.json with generated_at and the facts used.
2. Run it once now.
3. Dispatch tab, styled as a municipal dispatch note: a header block (To: PMC, PCMC, Khadki Cantonment Board; Week of <date>; From Sentinel-2 pass of <date>), then two columns, English and मराठी (the .mr class, Anek Devanagari, line height 1.6). Each action is a row: body, stretch, clear by, about N t, reason. A small ink-3 line: "Drafted by Gemini from the figures above. Check before sending." A quiet secondary "Regenerate" button that runs brief.py and reloads. The app never calls Gemini any other way.
Run it, commit "dispatch brief".
```

## Prompt 12 — Design QA pass

Accept edits. Claude Code takes its own screenshots of the running app and critiques them against DESIGN.md. The browser it downloads is about 150 MB, so switch to your phone hotspot if the venue Wi-Fi is slow. If the install fails, paste your own screenshot (Ctrl+V) and send only step 2 onwards.

```text
Read @DESIGN.md. Milestone M8: design QA. Don't add features or change logic.

1. Install playwright + chromium in the venv. Write tools/shoot.py: open http://localhost:8501 at 1440x900, wait until the map has loaded, save outputs/qa_top.png (first screen) and outputs/qa_full.png (full page). Run it and look at both images.
2. Critique the screenshots against DESIGN.md like a senior product designer preparing a jury demo. List every failure:
   - any Streamlit default chrome or widget styling, default blue or red, default Plotly colours, emoji, icon-pack icons;
   - text not in Anek (spot the system fallback), sizes outside the type scale, all-caps labels;
   - left edges that don't line up between masthead, headline, map, panel and ribbon; uneven vertical rhythm (use 24 / 32 / 48);
   - lines over 72ch, captions that state the obvious, any "insights" or "AI-powered" copy;
   - colours outside the token list; bloom violet anywhere except forecast-to-cross;
   - at 1440x900 the first screen must show masthead, headline, figures and the top of the map without scrolling.
3. Fix the top 8 issues, in ui/ only. Re-shoot and give me the before and after file names.
4. Then remove one decorative element that carries no information.
Commit "design QA".
```

## Prompts 13–15 — Final check, README, pitch, video

Feature freeze is 5:30 PM. After that, only these.

**Prompt 13, final check (17:30)**

```text
Final check, no new features. Confirm the app is using the real coverage.parquet and not the mock (the "Sample data" chip must be gone). Run every pipeline script in order using cached data, start the app, list anything that errors and fix only those. Confirm .env is gitignored and no key appears anywhere in the repo or git history. Commit "final" and show me git log --oneline.
```

**Prompt 14, README (17:35)**

```text
Write README.md for judges, under 120 lines, in the same plain voice as DESIGN.md. Sections: the problem in 3 lines with the source links from @AquaSis.md; what AquaSis does; screenshot (outputs/qa_top.png); how it works as a short list (Sentinel-2 -> channel mask -> Random Forest -> coverage per stretch -> attribution + XGBoost forecast -> Gemini dispatch note -> Streamlit); datasets with links; models with their honest metrics from outputs/model_metrics.json; design notes (palette from silt and chlorophyll, violet = the hyacinth flower and only for stretches about to cross the action line, Anek by Ek Type for English and Marathi, the Sangam mark); how to run (venv, .env keys, scripts in order, streamlit run app.py); limitations; next steps (pilot with PMC and PCMC). Then push to GitHub and give me the link.
```

**Prompt 15, pitch script (17:40)**

```text
Write a 2-minute pitch script following the demo flow in section 5 of @AquaSis.md. 15 s: the problem, opening with the May 2025 Mundhwa mats and PMC blaming upstream bodies. 15 s: why removal fails today (reactive, split across 3 bodies, no shared record). 60 s: live demo, saying exactly what I click and say: latest pass and headline; pick May 2025 and Mundhwa turns dark green; the ribbon shows the PCMC / Khadki / PMC split; Sources tab: "upstream stretch X leads Mundhwa by about N days"; Forecast: violet stretches, with the line "Violet is the flower. When a stretch turns violet, it is about to bloom and seed, so clear it now."; Dispatch note in English and Marathi with tonnes for biogas. 15 s: impact and sustainability. 15 s: honest limits (10 m pixels, association not proof) and next step (pilot with PMC). Use my real numbers from outputs/. Short spoken sentences.
```

**Demo video (17:40–17:48).** Record your screen for 2 minutes while you follow the pitch script: QuickTime on Mac, Win+G on Windows, or OBS. Use the browser in full screen at 1440×900 or close to it, with no other tabs visible. If the live demo breaks during judging, play the video. Submit by 17:50.

## Rescue prompts

Copy one of these the moment a problem has eaten 15 minutes. The guide's Part 4 prompts still apply too.

**It still looks like a default Streamlit app** (paste a screenshot first)

```text
[screenshot] This still reads as a default Streamlit app. Compare it to @DESIGN.md element by element and list each mismatch (chrome, fonts, colours, spacing, widgets, chart styling). Fix them in ui/theme.py and ui/components.py only, using [data-testid] selectors. Don't touch logic. Reload and tell me what changed.
```

**CSS or fonts aren't applying**

```text
The custom CSS or fonts aren't applying. Check in order: inject_css() runs before any other element; server.enableStaticServing is true and the font files are served at http://localhost:8501/app/static/fonts/<file> (curl it); the @font-face names match font-family; the selectors use data-testid, not st-emotion-cache classes. Fix the first broken link in that chain only, then reload.
```

**The ribbon looks generic**

```text
[screenshot] The ribbon is the signature element and it reads like a progress bar. Keep the data and fix the craft per @DESIGN.md: cell widths proportional to length, 2px gaps, Sangam mark at the confluence, jurisdiction brackets with real tick ends and labels below, the selected cell outlined, the bloom bar above forecast cells, enough vertical breathing room (32px above and below). No new colours.
```

**The map is slow or flickers**

```text
The map reruns or flickers. Make sure st_folium uses a fixed key and returned_objects=["last_object_clicked"] only; simplify centreline geometry to 5 m tolerance; precompute colours per date into a dict cached with st.cache_data; don't rebuild the folium map unless the date or selected stretch changed.
```

**Earth Engine timed out or is too slow**

```text
Earth Engine is timing out. Make it cheaper without changing output files: process only wide_enough stretches, keep scale 10 m but clip to the channel polygons, use reduceRegions instead of per-feature getInfo, split each year into two halves, and drop years before 2022 if needed. Rerun newest years first.
```

**Earth Engine login is broken**

```text
Earth Engine auth isn't working. Switch this step to Microsoft Planetary Computer (pystac-client + planetary-computer + odc-stac, collection sentinel-2-l2a, no account needed, SCL band for cloud masking) and keep the same output files and columns so nothing downstream changes.
```

**Going in circles**

```text
Stop. We've tried twice. Summarise what we tried and why it failed, then propose the fallback from section 6 of @AquaSis.md or a simpler route to the same demo result. Wait for my OK.
```

**Context getting long**

```text
Update PLAN.md with what is done, what is next and any gotchas, then commit.
```

Then type `/clear` and paste: `Read @CLAUDE.md @PLAN.md @DESIGN.md and continue with the next unchecked milestone.`

## Today's cut list

If you're more than 20 minutes behind, cut from the top. Design polish is never on this list: on a short afternoon a clean, credible screen does more for you than one extra feature.

1. Random Forest: use the NDVI > 0.3 rule instead, but only once the XGBoost forecast metric exists, so one honest ML metric remains.
2. Dates before 2022 (fewer Earth Engine jobs; 2025 holds the news-matched events).
3. River × time chart in the Sources tab (keep the ranked attribution list).
4. Marathi half of the dispatch note (keep English).
5. Biomass popover (keep one fixed, cited figure in the figure row).

Never cut: satellite-derived coverage on the map, one honest ML metric, the ranked dispatch output, the ribbon, the demo video.
