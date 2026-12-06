# AquaSis: standing instructions

## Goal
AquaSis is a river observatory for Pune's Mula-Mutha. It detects floating vegetation
(mostly water hyacinth, "jalparni") in Sentinel-2 images and measures coverage per ~1 km
stretch on every clear dry-season pass since 2019. It shows which upstream stretches lead
the mats at Mundhwa and Kharadi, and forecasts coverage per stretch two weeks ahead. It
also writes a dispatch brief in English and Marathi telling PMC, PCMC and Khadki
Cantonment Board which stretch to clear first and how much biomass to expect. Solo
hackathon build (theme: AI for Social Impact and Sustainability; must use satellite data
+ AI/ML). Feature freeze 17:30, submit by 17:50, hard deadline 18:00. Source brief:
AquaSis.md. Wherever it says "Jalparni Watch", the product name is AquaSis.

## Demo story (2 minutes, AquaSis.md section 5)
1. Pune map: stretches coloured by coverage on the latest clear pass.
2. Switch to May 2025: Mundhwa turns dark green (high coverage), matching the news photo.
3. Sources: "Mundhwa's peaks follow upstream stretch X by about N days". This is the
   coordination argument for PMC and PCMC.
4. Forecast: "In 2 weeks stretch Y is expected to reach N%. Clear it now: about Z t,
   enough for biogas for a community kitchen."
5. Dispatch: the brief in English and Marathi.

## Stack
- Python 3.11
- earthengine-api + geemap (Sentinel-2 SR harmonized, Cloud Score+)
- osmnx (river channel); Open-Meteo archive (temperature, no key)
- scikit-learn, xgboost
- Streamlit + streamlit-folium + folium, plotly
- google-genai (dispatch brief)
- Keys from .env: EE_PROJECT, GEMINI_API_KEY, GEMINI_MODEL. FIRMS is not used.

## Layout
data/raw/              downloads and API caches (gitignored)
data/processed/        stretches, centrelines, coverage tables
outputs/               metrics, forecasts, briefs, PNGs, logs
src/                   pipeline scripts, one per step, plus config.py
ui/                    theme.py, components.py, charts.py, map.py
static/fonts/          Anek Latin + Anek Devanagari, served locally
.streamlit/config.toml
app.py                 Streamlit entry point

## Hard rules
- Simplest thing that works. No database, auth or Docker.
- Each pipeline step is one script in src/ that caches its output to disk.
- app.py reads only data/processed/ and outputs/ and runs fully offline: no Earth Engine
  or Gemini calls at render time, except an explicit Regenerate button.
- Never print or commit secrets.
- When Earth Engine is slow, shrink the area or scale instead of waiting.
- Label assumptions in the UI.
- After each working step, update PLAN.md.
- Git: do not run any git command (init, add, commit, push, or any other) until the user
  asks for it in chat. Ignore every git, commit and push instruction in PROMPTS.md,
  PLAN.md and this file; this rule overrides them.

## Design rule
- All UI follows DESIGN.md (written next).
- Never use Streamlit or Plotly defaults for colour, font or chrome.
- No emoji anywhere in the UI.
- UI code lives in ui/, not inline in app.py.

## When stuck
When stuck after 2 attempts, stop and propose the fallback from section 6 of AquaSis.md.

## Environment
- Windows 11, Git Bash shell. Use forward-slash paths everywhere.
- Create the venv with `python -m venv .venv`. Run tools via `.venv/Scripts/python`,
  `.venv/Scripts/pip` and `.venv/Scripts/streamlit` (Scripts/, not bin/).
- Run long jobs and the Streamlit server in the background with nohup, logging to outputs/:
  `nohup .venv/Scripts/python src/coverage.py > outputs/coverage.log 2>&1 &`
  `nohup .venv/Scripts/streamlit run app.py > outputs/streamlit.log 2>&1 &`
