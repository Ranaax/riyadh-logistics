# Riyadh Micro-Fulfillment Site Selection

**[Try the live demo on Hugging Face](https://huggingface.co/spaces/rana-aa/Riyadh-logistics)**

A working prototype that tells a delivery company **where Riyadh needs new
last-mile delivery hubs**: which districts are far from current courier
coverage while having enough people to justify a hub, and the fewest new
sites that would reach the most of them.

It has two parts working together: a deterministic scoring engine that
ranks all 187 Riyadh city districts by need, and an AI advisor (RAG +
tool calling) that explains those rankings in plain language, grounded in
real market sources instead of a generated guess. Built for the Infinite
PL Data & AI GDP case study.

## Screenshots

| | |
|---|---|
| ![Dashboard overview](docs/screenshots/dashboard-overview.webp) | ![All 187 districts on the map](docs/screenshots/map-all-districts.webp) |
| ![Recommended new sites](docs/screenshots/recommended-sites.webp) | ![A recommended site and its 5 km reach](docs/screenshots/site-reach.webp) |
| ![Advisor chat](docs/screenshots/advisor-chat.webp) | |

## What it does

**Map tab** scores all **187 Riyadh city districts** against 16 real
courier branches (Naqel, Aramex, SMSA, DHL, pulled from live location
search, not government industrial zones). Each district is drawn as its
real municipal boundary and sorted into one of four categories, so
different problems don't get mixed into one number:

- 🔴 **Coverage gap**: no branch within 5 km, *and* enough demand
  (`demand_weight ≥ 0.35`) to justify a new site. The "build here" list.
- 🟣 **Capacity opportunity**: already within 5 km of a branch, but demand
  is high (`≥ 0.75`). A candidate for *expanding* a branch, not opening one.
- 🟢 **Well served**: reachable, not high-demand. No action needed.
- ⚪ **Low priority**: far from any branch, but demand is too thin
  (`< 0.35`) to act on. Kept visible rather than dropped or mislabeled
  "well served".

With all companies' branches, that comes to **80 coverage gaps, 36
capacity opportunities, 52 well served and 19 low priority**. A courier
filter recomputes every distance and table as if only that company's
branches existed. Click any row in any table to zoom the map to it.

**Recommended new sites.** One hub per gap district would be far too many,
so a greedy picker chooses the fewest sites instead: it adds one site at a
time at whichever district centre would bring a branch within 5 km of the
most people still uncovered, and stops when the next site would reach
fewer than 25,000 people. Result: **23 sites reach 98% of the ~3.05 million
people living in coverage-gap districts**, and the first 8 reach 61%.
Clicking a site zooms the map to it and draws its 5 km reach, highlighting
the districts it covers.

**Candidate sites tab**: one proposed pin per coverage-gap district,
pushed a short distance away from the nearest existing branch (a geometric
heuristic, not a claim about a specific real parcel). Filterable by
courier company, city zone and district name.

**Advisor chat tab**: a RAG-grounded agent (Gemini with automatic function
calling) that answers using only retrieved source snippets (TGA, GASTAT,
Knight Frank and others, 9 sourced documents) and three live tools
(`compute_gap_score`, `get_top_gap_locations`, `get_capacity_opportunities`)
rather than inventing numbers. Works with **no API key** too: it falls back
to a raw retrieval + tool-call printout, so the pipeline is inspectable
either way.

## Run locally (Windows)

```bat
cd riyadh-logistics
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

## About the API keys
The Map tab and the retrieval pipeline work with **no API key**. Try
`python gap_score.py` or `python agent.py` directly to see the scoring
engine and the retrieval + tool pipeline on their own.

- `GEMINI_API_KEY` upgrades the Advisor chat from a raw retrieval printout
  into a natural-language answer with live tool calling. It uses the
  `google-genai` SDK; the model defaults to `gemini-3.5-flash-lite` and can
  be changed with the `GEMINI_MODEL` environment variable.
- `CARTO_KEY` (optional) gives the map CARTO's light basemap. Without it,
  the map falls back to standard OpenStreetMap tiles.

## File guide
- `data/riyadh_geo.py`: the original 37 hand-weighted district demand
  points, the 16 real courier branches, and a loader that adds the other
  150 districts from `extra_district_boundaries.geojson`
- `data/district_population.json`: estimated residents for all 187
  districts
- `gap_score.py`: deterministic scoring engine: haversine distance, the
  coverage/capacity/low-priority classification, the candidate-site
  heuristic and the greedy `recommend_sites` picker. Pure Python + pandas
  (no geopandas/shapely, which avoids native GDAL installs on Windows)
- `district_boundaries.py`, `riyadh_district_boundaries.geojson` and
  `extra_district_boundaries.geojson`: real district polygons for all 187
  districts (see the module docstring for how they were matched)
- `rag_store.py`: the 9 source snippets used in the data story + a
  pure-Python TF-IDF retriever
- `agent.py`: RAG + tool-use orchestration (Gemini, automatic function
  calling)
- `app.py`: the Gradio dashboard tying it all together

## Data sources
- **District boundaries**: [homaily/Saudi-Arabia-Regions-Cities-and-Districts](https://github.com/homaily/Saudi-Arabia-Regions-Cities-and-Districts),
  collected from maps.address.gov.sa. **GPL-2.0 licensed**, worth a look
  before any further redistribution of this repo.
- **Population**: [Kontur Population: Saudi Arabia](https://data.humdata.org/dataset/kontur-population-saudi-arabia)
  (2026-12-01 release, CC BY 4.0), 400 m H3 hexagons overlaid on each
  district polygon by area.
- **Courier branches**: geocoded from live location search.
- **Market context**: 9 sourced documents listed in `rag_store.py`.

## Known limitations
- Demand weights for the original 37 districts are a reasoned proxy
  (density and income pattern). The other 150 are derived from population
  density, mapped onto the spread of those 37. Neither is official order
  data, which isn't published below the regional level.
- Population is a modelled estimate (Kontur), not a census count per
  district.
- The 5 km service radius, the 0.75 "high demand" and 0.35 "low priority"
  thresholds, and the 25,000-people cutoff for new sites are reasoned
  defaults, not fitted numbers.
- Recommended sites are placed at district centres, not at specific
  available parcels.
