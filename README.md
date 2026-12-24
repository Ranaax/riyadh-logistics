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

## How it works
1. **Map**: drew all 187 Riyadh city districts from their real municipal
   boundaries and estimated each one's population from Kontur's 400 m
   population grid.
2. **Score**: a fixed scoring engine rates every district by distance to
   the nearest courier branch and by demand, then sorts it into one of the
   four categories above.
3. **Recommend**: a greedy picker places the fewest new hubs needed to bring
   a branch within 5 km of the most people, stopping when the next site
   would reach fewer than 25,000.
4. **Ground**: TF-IDF retrieval over 9 sourced market documents.
5. **Reason**: Gemini calls the scoring tools to answer questions instead
   of guessing numbers.
6. **Show**: a Gradio dashboard with the map, recommended sites, candidate
   sites and the advisor chat. Clicking a recommended site shows its 5 km
   reach on the map.

## Built with
Python, pandas, Gradio, Folium, Gemini API (function calling), TF-IDF
retrieval (RAG), and Kontur population data processed with GeoPandas.

## Data sources
- **District boundaries**: [homaily/Saudi-Arabia-Regions-Cities-and-Districts](https://github.com/homaily/Saudi-Arabia-Regions-Cities-and-Districts),
  collected from maps.address.gov.sa (GPL-2.0).
- **Population**: [Kontur Population: Saudi Arabia](https://data.humdata.org/dataset/kontur-population-saudi-arabia)
  (2026-12-01 release, CC BY 4.0), 400 m H3 hexagons overlaid on each
  district polygon by area.
- **Courier branches**: geocoded from live location search.
- **Market context**: 9 sourced documents from TGA, GASTAT, Knight Frank and others.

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
