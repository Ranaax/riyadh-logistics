"""
Real Riyadh district boundary polygons, matched to the district names used
in riyadh_geo.DISTRICTS.

Source: homaily/Saudi-Arabia-Regions-Cities-and-Districts (GitHub, GPL-2.0
licensed, data collected from https://maps.address.gov.sa/), filtered down
from the full Saudi Arabia file (3,732 districts) to Riyadh city only
(city_id == 3, 189 districts), then matched to our 37 district names.

Matching method: exact/normalized name match first, then verified (and for
ambiguous cases, decided) by comparing each candidate polygon's centroid
against the lat/lon already stored in DISTRICTS. Two districts split into
"East"/"West" halves in the source data are merged into a single
MultiPolygon feature here (Umm Al Hamam) so app.py only needs one lookup.

Coverage: 34 of 37 districts matched to a real polygon. Three did not, and
still fall back to the circle marker in app.py:

  - "Al Naseem": the source splits this into "East Naseem" and "West Naseem"
    districts, and our stored point sits 4-7km from both centroids - not
    close enough to confidently pick one, and merging both into a MultiPolygon
    would misrepresent a single named point as spanning two named districts.
    Left unmatched rather than guessed.
  - "Diriyah": not present under Riyadh city (city_id 3) in this dataset at
    all - Diriyah is its own separate municipality/city, not a district of
    Riyadh proper, so it's out of scope for a "Riyadh city districts" file.
  - "King Salman Neighborhood": formed in 2023 from a merger of Al Wahah and
    Salahuddin (per riyadh_geo.py's own comment on that entry). This dataset
    predates the merge and still lists the two pre-merger districts.

Bonus finding from the matching process, unrelated to boundaries but worth
fixing separately: DISTRICTS' "Al Qirawan" point (24.8800, 46.6300) is
~8.6km from the real "Al Qairawan Dist." polygon centroid (~24.857, 46.549).
For comparison, SUPPLY_CLUSTERS' "Naqel Express (Al Qirawan)" entry
(24.847199, 46.563751) lines up with the real district much better - so the
*demand* point for Al Qirawan looks miscoded relative to the *supply* point
of the same name in the same file. Not fixed here since it's a data issue
in riyadh_geo.py, not a boundaries/visualization one.
"""
import json
import os
import warnings

_PATH = os.path.join(os.path.dirname(__file__), "riyadh_district_boundaries.geojson")

# district name (matches riyadh_geo.DISTRICTS "name") -> GeoJSON geometry
# dict (Polygon or MultiPolygon). Only districts with a confident match are
# present - see module docstring for what's missing and why.
#
# Loading is defensive on purpose: this file is a large generated artifact
# (not hand-written), so if it's ever missing - a fresh clone before the
# generation step has run, a deploy that didn't carry it, etc. - the whole
# app should still boot and every district should fall back to the
# CircleMarker rendering in app.py, exactly like the 3 individually
# unmatched districts already do. A missing boundary file should degrade
# the map, not crash the app.
try:
    with open(_PATH, encoding="utf-8") as _f:
        _GEOJSON = json.load(_f)
    BOUNDARIES = {
        feature["properties"]["district"]: feature["geometry"]
        for feature in _GEOJSON["features"]
    }
except FileNotFoundError:
    warnings.warn(
        f"district_boundaries.py: {_PATH!r} not found - all districts will "
        "fall back to circle markers instead of real polygons. Run the "
        "boundary-generation step (see CHANGES.md) to restore them."
    )
    BOUNDARIES = {}


def get_boundary(name):
    """Real polygon geometry for a district name, or None if we don't have
    a confidently-matched boundary for it - callers should fall back to a
    circle marker at the district's lat/lon in that case."""
    return BOUNDARIES.get(name)
