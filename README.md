# Riyadh Micro-Fulfillment Site Selection

A working prototype that tells a delivery company **which part of Riyadh
most needs a new last-mile delivery point**, based on how far current
demand is from current courier coverage — and, just as importantly, where
it *doesn't*, even if a district happens to sit far from a branch.

It has two parts working together: a deterministic scoring engine that
ranks Riyadh districts by need, and an AI advisor (RAG + tool-calling)
that explains those rankings in plain language, grounded in real market
sources instead of a generated guess. Built for the Infinite PL Data & AI
GDP case study.

## Screenshots

| | |
|---|---|
| ![Dashboard overview](docs/screenshots/dashboard-overview.png) | ![Map with real district polygons](docs/screenshots/map-polygons.png) |
| ![Coverage gaps table](docs/screenshots/coverage-gaps-table.png) | ![Capacity opportunities and low priority tables](docs/screenshots/capacity-low-priority.png) |
| ![Advisor chat](docs/screenshots/advisor-chat.png) | |

*(Drop your 5 screenshots into `docs/screenshots/` using the filenames
above — see "Adding the screenshots" below.)*

## What it does

**Map tab** — scores all 37 Riyadh districts against 16 real courier
branches (Naqel, Aramex, SMSA, DHL — pulled from live location search,
not government industrial zones) and sorts every district into one of
four categories, so different problems don't get conflated into one
number:

- 🔴 **Coverage gap** — no branch within 5km, *and* enough demand
  (`demand_weight ≥ 0.35`) to justify a new site. The actual "build here"
  list.
- 🟣 **Capacity opportunity** — already within 5km of a branch, but
  demand is high (`≥ 0.75`) — a candidate for *expanding* an existing
  branch, not opening a new one.
- 🟢 **Well served** — reachable, not high-demand. No action needed.
- ⚪ **Low priority** — far from any branch, same as a coverage gap, but
  demand is too thin (`< 0.35`) to act on. Kept visible rather than
  silently dropped or mislabeled "well served," since it's neither — a
  store won't open somewhere with no demand just because the nearest
  branch happens to be far.

Districts render as their **real municipal boundary polygons** where a
match exists (34 of 37 — see `district_boundaries.py` for the 3 that
don't and why), not just dots. A courier-company filter recomputes every
distance and every table live, as if only that company's branches were
the live supply network. Click any row in any table to recenter the map
on it.

**Candidate sites tab** — one proposed new-site pin per coverage-gap
district, pushed a short distance away from the nearest existing branch
(a geometric heuristic, not a claim about a specific real parcel).
Filterable by courier company, city zone (Central / NE / NW / SE / SW),
and district name.

**Advisor chat tab** — a RAG-grounded agent (Gemini, automatic function
calling) that answers using only retrieved source snippets (TGA, GASTAT,
Knight Frank, etc. — 9 sourced documents) and three live tools
(`compute_gap_score`, `get_top_gap_locations`, `get_capacity_opportunities`)
rather than inventing numbers. Works with **no API key** too — falls back
to a raw retrieval + tool-call printout, so the pipeline is inspectable
either way.

## Run locally (Windows)

```bat
cd riyadh_logistics
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```
Open `.env` and paste your real key in place of `your_key_here`. `.env`
is listed in `.gitignore`, so it never gets pushed to GitHub even if you
push this whole folder.
```bat
python app.py
```
Then open the local URL Gradio prints (default `http://0.0.0.0:7860`).

*(If you're using a `uv`-managed venv instead of a plain one and `pip` isn't
on the PATH inside it, use `uv pip install -r requirements.txt --python .venv\Scripts\python.exe`.)*

(Alternative without `.env`: `set GEMINI_API_KEY=your_key_here` before
running, or `$env:GEMINI_API_KEY="your_key_here"` in PowerShell.)

## Getting a Gemini API key (free)
1. Go to https://aistudio.google.com/apikey
2. Sign in with a Google account and create a key
3. Gemini has a free tier, so no billing setup needed for a prototype this size

## About the API key
The Map tab and the retrieval pipeline work with **no API key** — try
`python gap_score.py` or `python agent.py` directly to see the scoring
engine and the retrieval+tool pipeline on their own.
Setting `GEMINI_API_KEY` upgrades the Advisor Chat tab from a raw
retrieval printout into a natural-language answer with live tool-calling
(model: `gemini-2.5-flash`). This is the recommended way to demo it, but
the underlying pipeline is inspectable either way.

## File guide
- `data/riyadh_geo.py` — 37 district demand points + 16 real courier
  branch locations (Naqel, Aramex, SMSA, DHL), geocoded via live search
- `gap_score.py` — deterministic scoring engine: haversine distance,
  the coverage/capacity/low-priority classification, and the candidate
  new-site point heuristic. Pure Python + pandas (no geopandas/shapely —
  avoids native GDAL install issues on Windows)
- `district_boundaries.py` + `riyadh_district_boundaries.geojson` — real
  district polygon geometry, matched to the 37 districts above (34/37
  matched; see the module docstring for the 3 that fall back to a point
  marker and why). Source: [homaily/Saudi-Arabia-Regions-Cities-and-Districts](https://github.com/homaily/Saudi-Arabia-Regions-Cities-and-Districts)
  (GitHub, **GPL-2.0 licensed** — worth a look before any further
  redistribution of this repo)
- `rag_store.py` — the 9 source snippets used in the data story + a
  pure-Python TF-IDF retriever (no scikit-learn/scipy — avoids native
  build issues on Windows)
- `agent.py` — RAG + tool-use orchestration (Gemini, automatic function calling)
- `app.py` — the Gradio dashboard tying it all together

## Known limitations (for the video walkthrough)
- District demand weights are a reasoned proxy (density/income pattern),
  not official per-district order data, which isn't publicly published
  below the regional level.
- The 5km service radius, the 0.75 "high demand" threshold, and the 0.35
  "low priority" floor are reasoned defaults, not fitted/calibrated
  numbers — worth saying so if asked.
- District boundary data (see above) is GPL-2.0 licensed; flag this if
  the project moves beyond a case-study submission.
- These, plus the demand-weight point above, are worth stating openly
  rather than presenting the prototype as more precise than it is.

## Adding the screenshots
Save your 5 screenshots into `docs/screenshots/` with these filenames,
then `git add docs/screenshots && git commit -m "Add README screenshots" && git push`:
- `dashboard-overview.png` — header, stat strip, breakdown bar
- `map-polygons.png` — the map with real district polygons colored by category
- `coverage-gaps-table.png` — the Coverage gaps row-list
- `capacity-low-priority.png` — Capacity opportunities + Low priority row-lists
- `advisor-chat.png` — the Advisor chat tab in action
