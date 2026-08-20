# UI restyle — dashboard style pass

## What changed
- **`app.py` — full visual restyle** to match a reference marketing-dashboard
  style the user shared (card-based sections, a segmented pill breakdown
  bar, uppercase-label/mono-number stat cards, light/dark toggle). Palette
  keeps the same 3 category colors this project has always used
  (coverage_gap / capacity_opportunity / well_served), retuned to a softer
  coral / purple / green so they read as one system; branch/supply markers
  get their own blue, kept separate from district-status colors everywhere
  (map, legend, stat cards).
- **New: KPI stat strip** on the Map tab (`build_stat_strip`) — 4 headline
  numbers (districts scored, coverage gaps, top-priority district, avg
  distance to nearest branch), recomputed on every company-filter change.
- **New: category breakdown bar** (`build_breakdown_bar`) — a single
  rounded bar split by district count into the 3 categories. This is the
  page's signature element: every district is counted exactly once, and
  switching the courier filter only moves where the cuts fall (same idea
  as the reference's "the bar is always the same length" line, adapted to
  what's actually true about *this* model — filtering changes what counts
  as nearby coverage, not how many districts exist).
- **New: light/dark toggle** (🌓 button in the header) — toggles Gradio's
  own `dark` class on `<html>`/`<body>` via JS, so both the native Gradio
  theme and the custom card CSS respond to the same switch.
- **Candidate sites tab**: added a small stat card showing the filtered
  candidate count; dataframes and the map/table area now use a consistent
  card treatment (`.panel-card` class) instead of bare Gradio defaults.
- **Advisor chat tab**: added two mini stat cards (source-document count,
  live tool count) above the chat, both pulled from the actual `rag_store`
  document list and `agent.py` tool list rather than hardcoded.
- **Bug fix, unrelated to styling**: `district_boundaries.py`'s geojson
  load is now wrapped in `try/except FileNotFoundError` — if the boundary
  file is ever missing, the app now falls back to circle markers for
  every district (with a `warnings.warn`) instead of crashing on import.
  Found while testing the restyle: the geojson file referenced by this
  module wasn't present in the project snapshot being worked from, and the
  `from data.riyadh_geo import ...` import in `app.py`/`gap_score.py`
  (despite the "already fixed" note below) was still present and broke
  `python app.py` outright. Both are fixed as of this pass — verify your
  live folder matches if you pulled this file separately.

## Design tokens
| Token | Light | Dark |
|---|---|---|
| Background | `#f1efea` | `#0d1420` |
| Card | `#ffffff` | `#131b29` |
| Border | `#e6e2d8` | `#202b3d` |
| Text | `#171a1f` | `#eef1f6` |
| Text muted | `#6b7280` | `#8d97a8` |

Category colors (same across both modes): coverage gap `#e2584f`, capacity
opportunity `#9b6bd6`, well served `#2ea968`, existing branch `#4a7de0`,
misc accent (advisor tab) `#159c92`. Numeric values use JetBrains Mono
(loaded via Google Fonts `@import`); everything else stays on the
project's existing Inter.

---

# Path B: real district boundary polygons

## What changed
- **New file `riyadh_district_boundaries.geojson`** — real Riyadh district
  polygons, trimmed and renamed to match `riyadh_geo.DISTRICTS`.
- **New file `district_boundaries.py`** — loads that file, exposes
  `get_boundary(name)` (returns a GeoJSON geometry or `None`).
- **`app.py`** — `build_map()` and `build_candidate_map()` now draw the real
  polygon (`folium.GeoJson`) for any district with a matched boundary, and
  fall back to the original `CircleMarker` for the 3 that don't. Same
  popups/tooltips/colors as before either way.
- **`gap_score.py` / `app.py`** — fixed `from data.riyadh_geo import ...` →
  `from riyadh_geo import ...`. This project has no `data/` subfolder, so
  that import was broken before this change too (unrelated to boundaries,
  found while testing).
- **No new runtime dependencies.** Still just `folium` + `pandas` — no
  `shapely`/`geopandas`/`h3`, consistent with this project's existing
  "avoid native geo deps" approach in `gap_score.py`.

## Data source
[homaily/Saudi-Arabia-Regions-Cities-and-Districts](https://github.com/homaily/Saudi-Arabia-Regions-Cities-and-Districts)
(GitHub, **GPL-2.0 licensed**, data originally collected from
maps.address.gov.sa). Downloaded `geojson/districts.geojson` (all of Saudi
Arabia, 3,732 districts), filtered to Riyadh city (`city_id == 3`, 189
districts). *Flagging the GPL-2.0 license here since it's a copyleft
license — worth a quick look if this project gets published/distributed.*

## Match coverage: 34 / 37
Matched by normalized name, verified against the lat/lon already in
`DISTRICTS` (checked the real polygon's centroid landed within a few km of
our stored point). Two source districts split into East/West halves
(`Umm Al Hamam`) are merged into one `MultiPolygon` feature so the app only
needs one lookup per district name.

**3 unmatched — still shown as the original circle marker, not silently
dropped:**
| District | Why no match |
|---|---|
| `Al Naseem` | Source splits this into "East Naseem"/"West Naseem"; our point sits 4–7km from both centroids — not close enough to confidently pick one, and merging both would misrepresent one point as two districts. |
| `Diriyah` | Not present under Riyadh city in this dataset — Diriyah is its own municipality, not a district of Riyadh proper. |
| `King Salman Neighborhood` | Formed in 2023 from a merger of Al Wahah + Salahuddin (per `riyadh_geo.py`'s own comment); this dataset predates the merge. |

## Bonus finding (not fixed, flagging for you)
Matching exposed a likely pre-existing coordinate bug: `DISTRICTS`' demand
point for **"Al Qirawan"** (24.8800, 46.6300) is ~8.6km from the real
"Al Qairawan Dist." polygon centroid (~24.857, 46.549). For comparison,
`SUPPLY_CLUSTERS`' "Naqel Express (Al Qirawan)" entry (24.847199,
46.563751) — same file, same intended place — lines up with the real
district far better. Looks like the demand point was geocoded off; worth a
quick fix in `riyadh_geo.py` separately from this change.
