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

Coverage: all 187 scored districts have a real polygon.

  - The original 37 districts: 34 come from riyadh_district_boundaries.geojson.
    The other 3 come from extra_district_boundaries.geojson:
      * "King Salman Neighborhood" = Al Wahah + Salahuddin merged (the
        dataset predates the 2023 merger).
      * "Al Naseem" = East Naseem + West Naseem merged. The stored point was
        moved to sit between them.
      * "Diriyah" = "Al Diriyah Dist." from the Ad Dir'iyah municipality
        (it is not under Riyadh city, city_id 3, in the source data).
  - 150 more Riyadh city districts also live in
    extra_district_boundaries.geojson, simplified (Douglas-Peucker,
    0.00005 deg) and rounded to 5 decimals. Each one carries its own
    lat/lon, population and demand_weight, and data/riyadh_geo.py adds them
    to DISTRICTS on import.

Population: Kontur Population dataset for Saudi Arabia (2026-12-01,
CC BY 4.0, 400 m H3 hexagons), overlaid on each district polygon by area.
The new districts' demand_weight comes from their population density,
mapped onto the spread of the original 37 hand-set weights.

The Al Qirawan demand point was also moved onto the real district.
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


# Boundaries for the 3 districts the main file can't match (Al Naseem = East + West
# Naseem merged, King Salman Neighborhood = Al Wahah + Salahuddin merged, Diriyah from
# the Ad Dir'iyah city list). Same source dataset as above.
_EXTRA_PATH = os.path.join(os.path.dirname(__file__), "extra_district_boundaries.geojson")
try:
    with open(_EXTRA_PATH, encoding="utf-8") as _f:
        BOUNDARIES.update({
            feature["properties"]["name"]: feature["geometry"]
            for feature in json.load(_f)["features"]
            if feature["properties"]["name"] not in BOUNDARIES
        })
except FileNotFoundError:
    pass
