# Build Plan + Claude Code Guide — the hour-by-hour plan, the prompts to paste, and how to drive Claude Code so you finish by 5:00 PM.
This file is your playbook for Sunday 6 Dec 2026. Part 0 is the 7:00 AM setup checklist (do it at home before you leave). Part 1 teaches Claude Code in 10 minutes. Part 2 is the **kickoff prompt**: give it the project letter you chose (A, B or C) and Claude Code writes a project-specific CLAUDE.md + PLAN.md you'll follow all day. Part 3 is the realistic hour-by-hour plan with a prompt for each block. Parts 4–6 are rescue prompts, the cut list, and submission/pitch prompts. You have **6.5 real build hours** (9:30–1:00 and 2:00–5:00). Plan for 5, because an hour always disappears somewhere.

---

## Part 0 — Morning setup, 7:00–7:45 AM (at home, before you leave)
Rule: the hackathon says you must build during the event. This setup is **accounts, installs and keys only. Don't write project code.** Check-in is 8:00–9:00, so leave enough travel time to Wagholi. Anything unfinished at 7:45 can be done in your seat during check-in, since it's setup, not building.

Do them in this order (the slowest first):

- [ ] **7:00 — NASA FIRMS MAP_KEY first:** https://firms.modaps.eosdis.nasa.gov/api/map_key/. It's free but comes by email, so request it first and let it arrive while you do the rest.
- [ ] **7:05 — Claude Code installed and logged in.** macOS/Linux/WSL: `curl -fsSL https://claude.ai/install.sh | bash`. Windows PowerShell: `irm https://claude.ai/install.ps1 | iex`. Then open a new terminal and run `claude --version`, then `claude` once to log in. (It needs a paid Claude plan or a Console account; the free plan doesn't include Claude Code.)
- [ ] **7:15 — Python 3.11 or 3.12** and **git** installed (`python --version`, `git --version`).
- [ ] **7:20 — Google Earth Engine:** register a Cloud project for noncommercial use at https://code.earthengine.google.com/register. Note the **project ID**. Then run `pip install earthengine-api` and `earthengine authenticate` once on your laptop. Access works as soon as you register.
- [ ] **7:30 — Gemini API key:** https://aistudio.google.com/apikey. Note the exact name of the current **Flash** model shown in AI Studio. You'll put it in `GEMINI_MODEL`.
- [ ] **7:35 — Create a `.env`** (add the FIRMS key when the email arrives):
  ```
  EE_PROJECT=your-gee-project-id
  FIRMS_MAP_KEY=xxxxxxxx
  GEMINI_API_KEY=xxxxxxxx
  GEMINI_MODEL=<flash model name from AI Studio>
  ```
- [ ] **7:40 — Copy the 4 markdown files** into one folder, e.g. `~/hackathon/`.
- [ ] **7:45 — Leave.** Laptop charged, charger, phone hotspot ready in case the venue Wi-Fi is bad, college ID, registration confirmation.

**If something fails in the morning:** Earth Engine login broken → use the Planetary Computer fallback (Part 4, no account needed). FIRMS email hasn't arrived by 10:00 → start with the Earth Engine `FIRMS` dataset, which needs no key. Claude Code install fails → paste the exact error into the claude.ai chat on your phone. (The FIRMS key matters only for A and B. C doesn't use FIRMS.)

---

## Part 1 — Claude Code in 10 minutes

### 1.1 How to start
```
cd ~/hackathon/<project-folder>
claude
```
Claude Code reads and edits files in that folder and runs commands **with your permission**. Everything happens in the terminal chat.

### 1.2 The controls you'll actually use
| Key / command | What it does | When to use it |
|---|---|---|
| `Shift+Tab` | Cycles modes: **Manual** (asks before each edit) → **accept edits** (edits files without asking) → **plan** (reads and plans, changes nothing) | Use **plan** for each new milestone, then **accept edits** to build fast |
| `Esc` | Stops Claude mid-answer. It keeps the work done so far | It's going the wrong way, or it's over-building |
| `Esc` `Esc` (empty prompt) | Rewind menu: go back to an earlier point in code or chat | A change broke things |
| `@filename` | Points Claude at a file | `@PLAN.md`, `@src/score.py` |
| `!command` | Runs a shell command yourself and shows Claude the output | `!python src/check_services.py` |
| `Ctrl+V` (Mac iTerm2: `Cmd+V`; Windows: `Alt+V`) | Pastes a screenshot | Show it a broken map or an error in the browser |
| `/clear` | Wipes the chat memory (files stay) | **Between milestones.** Keeps it fast and focused |
| `/compact` | Shrinks a long chat into a summary | When you can't clear mid-task |
| `/init` | Creates a CLAUDE.md from the code | Not needed. The kickoff prompt writes a better one |
| `/usage` | Shows how much of your plan limit you've used | Check it at lunch |

### 1.3 The 8 rules that save hackathons
1. **CLAUDE.md is its memory.** Claude reads it at the start of every session. Put the goal, stack, folder layout and rules there (the kickoff prompt does this).
2. **One milestone per prompt, with "Done when …".** A vague request gets a vague result. "Write X, run it, show me the output. Done when file Y exists and Z prints."
3. **Plan first for anything big.** `Shift+Tab` into plan mode → read the plan → approve or correct it → switch to accept edits.
4. **Make it run its own code.** Always end with "run it and show me the output". It fixes its own errors faster than you can.
5. **Paste exact errors and screenshots.** Don't describe them. Paste the traceback, or `Ctrl+V` a screenshot.
6. **Commit after every working step.** Say: "commit with message '<step>'". If something breaks later, you can roll back.
7. **`/clear` between milestones**, after asking it to update PLAN.md with what's done. A fresh context is faster and makes fewer mistakes.
8. **Fight over-engineering.** Repeat "simplest thing that works, no database, no auth, no Docker, no extra features". Claude likes to add polish. You need a demo.

### 1.4 The prompt formula
```
Context: <which files to read, e.g. @PLAN.md @src/config.py>
Task: <one concrete thing>
Constraints: <keep it simple / offline / under N lines / don't touch app.py>
Done when: <file exists / command prints X / map shows Y>
Then: run it, show me the output, and if it works commit with message "<msg>".
```

### 1.5 Things NOT to do
- Don't paste API keys into the chat. Keep them in `.env`.
- Don't let it call Earth Engine or Gemini **live during the demo**. Precompute everything into files and let the app read files.
- Don't let one bug eat more than 20 minutes. Use a rescue prompt (Part 4) or the cut list (Part 5).
- Don't approve commands you don't understand that delete files (`rm -rf`) or install things globally.

---

## Part 2 — The KICKOFF prompt (makes your project-specific plan file)
Run this **at 9:30 AM**, right after the kick-off, in plan mode, in your new project folder, with your chosen project file copied in.

Replace `<LETTER>` and `<FILE>`:
- A → `A_AshSlope.md`
- B → `B_Pirul_Pathfinder.md`
- C → `C_Jalparni_Watch.md`

```
I am a solo participant in a hackathon (theme: AI for Social Impact and Sustainability, must use satellite data and AI/ML). Build window today: 9:30–13:00 and 14:00–17:00. Hard submission deadline 17:30, but I want everything finished by 16:45. I am new to Claude Code.

I have chosen Project <LETTER>. Read @<FILE> carefully — it contains the scope, data, method, demo flow, risks and step prompts.

Create two files and nothing else (no code yet):

1. CLAUDE.md — your standing instructions for today. Include:
   - One-paragraph project goal and the 2-minute demo story.
   - Tech stack: Python 3.11, Earth Engine Python API (geemap), FIRMS API, OpenStreetMap via osmnx, scikit-learn/XGBoost, Streamlit + streamlit-folium, google-genai (Gemini). Keys come from .env (EE_PROJECT, FIRMS_MAP_KEY, GEMINI_API_KEY, GEMINI_MODEL).
   - Folder layout (data/raw, data/processed, outputs, src/, app.py).
   - Hard rules: simplest thing that works; no database/auth/Docker; every pipeline step is a separate script that caches its output to disk so reruns are instant; the Streamlit app must run fully offline from cached files; never print or commit secrets; keep the area small and the resolution coarse when Earth Engine is slow; label assumptions clearly in the UI; after each working step, update PLAN.md and commit.
   - "When stuck for more than 2 attempts, stop and propose the fallback from section 6 of the project file."

2. PLAN.md — a checklist of milestones with time boxes that fit my day:
   M0 skeleton + service checks (9:30–10:00)
   M1 data download/caching (10:00–11:00)
   M2 ML model + metrics (11:00–12:15)
   M3 first map on screen in Streamlit (12:15–13:00) ← must exist before lunch
   M4 scoring/ranking/forecast logic wired into the app (14:00–15:00)
   M5 Gemini brief + before/after or charts + polish (15:00–16:00)
   M6 feature freeze, README, screenshots, demo video, pitch (16:00–16:45)
   For each milestone: goal, the exact files to create, a "Done when" test, the fallback if it runs late, and which step prompt in the project file to use. Add a "Status" line I will update. Add a short "Cut list" in priority order.

Show me both files for approval before writing them.
```
After you approve: switch to **accept edits** (`Shift+Tab`) and say "write them". Then run `git init` and commit.

---

## Part 3 — Hour-by-hour plan (realistic)

| Time | What you do | Prompt to paste | Checkpoint |
|---|---|---|---|
| **7:00–7:45** | Morning setup at home (Part 0), then leave | — | Claude Code logged in, Earth Engine works, keys in `.env` |
| **8:00–9:00** | Check in, sit near a socket, open your laptop. Finish any leftover Part 0 items. Make the project folder, copy in the .md files and `.env`. Test the internet; switch to the hotspot if needed. | — (no coding before the official start) | Laptop ready, keys at hand |
| **9:00–9:30** | Kick-off. Confirm "AI for Social Impact and Sustainability". Lock in your project letter. **Don't switch later.** | — | Decision made |
| **9:30–9:45** | Generate CLAUDE.md + PLAN.md | **Part 2 kickoff prompt** (plan mode) | Both files exist, committed |
| **9:45–10:15** | Skeleton + service checks | **Section 7 "Setup prompt"** of your project file | `check_services.py` prints 4× PASS |
| **10:15–11:00** | Data step(s) | Project file **Step 1** (A, C) or **Steps 1–2** (B) | Cached files in `data/processed/` |
| **11:00–12:15** | ML model + metrics | Project file **Step 2** (A) or **Step 3** (B) or **Step 2** (C) | `outputs/model_metrics.json` exists, numbers printed |
| **12:15–13:00** | First map on screen. Even ugly is fine. | "Build the simplest Streamlit app that shows <main layer> on a folium map from cached files. Run it." | **A map in the browser before lunch.** Commit. |
| **13:00–14:00** | Lunch. Eat. Optionally start a long Earth Engine export/cache job before you leave. | "Start <script> and tell me how to check it finished" | — |
| **14:00–15:00** | Core logic: danger score + images (A, Steps 3–4) / priority + centres (B, Step 4) / coverage + attribution + forecast (C, Steps 3–4) | Those step prompts, then the app prompt (Step 5) | Numbers make sense; app shows them |
| **15:00–15:45** | Gemini brief + before/after or charts. **Ask the mentor for feedback (check-ins start at 3:00).** | Step 6 prompt (Gemini) | Brief shows in the app (cached) |
| **15:45–16:15** | Polish: title, legend, 4 big numbers, "assumptions" note, model card | "Polish the UI: …" (see Part 6) | Looks clean in a screenshot |
| **16:15** | **FEATURE FREEZE.** No new features after this. | — | — |
| **16:15–16:45** | README, screenshots, record a 2-min demo video (backup if the live demo fails), slides/pitch | Part 6 prompts | Repo pushed, video saved |
| **16:45–17:15** | **Submit.** Don't wait for 17:25. | — | Submission confirmed |
| **17:30–19:00** | Judging. Practise the 2-min story. | — | — |

**Checkpoint rule:** if you're **more than 30 minutes behind** at any checkpoint, cut the next item on your Cut list (Part 5). Don't push lunch or the freeze back.

---

## Part 4 — Rescue prompts (copy when stuck)
**Error you don't understand**
```
This failed. Here is the full error: <paste>. Explain the cause in 2 lines, fix it with the smallest change, rerun, and show me the output. Don't refactor anything else.
```
**Going in circles (2+ failed fixes)**
```
Stop. We've tried twice. Summarise what we tried and why it failed, then propose the fallback from section 6 of the project file, or a simpler approach that gets the same demo result. Wait for my OK.
```
**Earth Engine too slow / "computation timed out" / "too many pixels"**
```
Earth Engine is timing out. Make it cheaper: reduce the AOI to <smaller area>, use scale 60 m (or 100 m), use reduceRegions instead of per-feature getInfo loops, and cache results to disk. Rerun.
```
**Earth Engine login broken**
```
Earth Engine auth isn't working. Switch this step to Microsoft Planetary Computer (pystac-client + planetary-computer + odc-stac or stackstac, collection sentinel-2-l2a, no account needed) and keep the same outputs/filenames so nothing downstream changes.
```
**Claude is over-building**
```
Too much. Revert to the last commit's approach and give me the minimal version: one function, no classes, no new dependencies, under 80 lines.
```
**App looks wrong** (screenshot pasted with Ctrl+V)
```
[screenshot] This is what I see. Expected: <describe>. Fix only the display issue.
```
**Context getting long / Claude getting slow or confused**
```
Update PLAN.md with what is done, what is next, and any gotchas we discovered. Then commit.
```
→ then type `/clear` and start the next milestone with "Read @CLAUDE.md and @PLAN.md and continue with the next unchecked milestone."

**You hit your usage limit:** keep the app running and finish the README and pitch yourself. Use claude.ai chat (paste the error and the file) for small fixes.

---

## Part 5 — Cut list (cut from the top first)
1. Extra languages (keep Hindi or Marathi plus English only).
2. Fancy UI (keep the map + 4 numbers + one panel).
3. The second ML model / hand-labelled classifier (fall back to the index or rule from the project file).
4. Live sliders recomputing everything (precompute 3 scenarios instead).
5. Area size (shrink to one forest division / one river stretch).
**Never cut:** satellite data on a map, one honest ML metric, the ranking/plan output, the Gemini brief, the demo video.

---

## Part 6 — Polish, submission and pitch prompts
**UI polish (15:45)**
```
Polish app.py without changing logic: clear title + one-line subtitle; a legend for every layer; 4 headline metrics at the top with st.metric; an "Assumptions & data sources" expander listing every assumption and dataset with its source; a "Model card" expander (algorithm, training data, test metric, limitations). Keep it fast.
```
**README (16:15)**
```
Write README.md for judges: problem (3 lines, with the source links from the project file), what it does, a screenshot placeholder, architecture (data → model → score → app, as a simple list), datasets with links, ML model and its honest metrics, how to run (venv, .env keys, scripts in order, streamlit run app.py), limitations, next steps. Under 120 lines.
```
**Pitch script (16:30)**
```
Write a 2-minute pitch script for judges following the "Demo flow" in the project file: 15s problem with one striking fact, 15s why existing systems miss it, 60s live demo steps (what I click, what I say), 15s impact and sustainability, 15s honest limitations + next step (pilot with the forest department / municipal corporation). Plain spoken English, short sentences.
```
**Final check (16:40)**
```
Do a final check: run every script in order from a clean state using the cached data, start the app, list anything that errors, and confirm .env is gitignored and no keys are in the repo. Then commit "final" and show me git log --oneline.
```

**Demo video:** record your screen for 2 minutes while you follow the demo flow (QuickTime on Mac, Win+G on Windows, or OBS). If the live demo breaks during judging, play the video.
