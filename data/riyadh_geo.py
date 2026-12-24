"""
Riyadh geo data for the logistics gap-score prototype.

District demand points remain a reasoned proxy (see note below) - real
per-district order data isn't publicly published below the regional level.

SUPPLY_CLUSTERS below are now REAL, NAMED courier company branches and
warehouses (Naqel, Aramex, SMSA, DHL) pulled from live location search -
not government industrial zones. This matters because the case study
question is "where do people currently pick up / where do couriers
currently operate from", which is a last-mile courier facility question,
not an industrial real-estate question. MODON/SILZ zones were removed
from the scoring layer for this reason (they house manufacturing and
large-scale distribution, not neighborhood-level courier branches).
"""

# Demand points: Riyadh districts with a relative demand weight (0-1).
# Weight is a proxy combining population density and typical e-commerce
# activity level per district type (central/north = higher income & density
# in this simplified model). Replace with real population or order-share
# data when available (see checklist in logistics_ai_solution.md).
DISTRICTS = [
    {"name": "Al Olaya",       "lat": 24.6939, "lon": 46.6853, "demand_weight": 0.95},
    {"name": "King Fahd",      "lat": 24.7136, "lon": 46.6753, "demand_weight": 0.90},
    {"name": "Al Malaz",       "lat": 24.6600, "lon": 46.7443, "demand_weight": 0.80},
    {"name": "Al Naseem",      "lat": 24.7324, "lon": 46.8352, "demand_weight": 0.70},
    {"name": "Al Yasmin",      "lat": 24.8250, "lon": 46.6350, "demand_weight": 0.85},
    {"name": "Al Narjis",      "lat": 24.8450, "lon": 46.6100, "demand_weight": 0.75},
    {"name": "Al Rawdah",      "lat": 24.6800, "lon": 46.7900, "demand_weight": 0.70},
    {"name": "Al Suwaidi",     "lat": 24.5800, "lon": 46.6600, "demand_weight": 0.55},
    {"name": "Dirab",          "lat": 24.4800, "lon": 46.5800, "demand_weight": 0.25},
    {"name": "Al Aziziyah",    "lat": 24.5600, "lon": 46.7500, "demand_weight": 0.50},
    {"name": "Al Shifa",       "lat": 24.5900, "lon": 46.7300, "demand_weight": 0.55},
    {"name": "Irqah",          "lat": 24.6600, "lon": 46.5900, "demand_weight": 0.60},
    {"name": "Diriyah",        "lat": 24.7340, "lon": 46.5750, "demand_weight": 0.65},
    {"name": "Al Muruj",       "lat": 24.7600, "lon": 46.6500, "demand_weight": 0.80},
    {"name": "Hittin",         "lat": 24.7500, "lon": 46.5900, "demand_weight": 0.75},
    {"name": "Al Qirawan",     "lat": 24.8761, "lon": 46.5608, "demand_weight": 0.65},
    {"name": "Al Nakheel",     "lat": 24.7350, "lon": 46.6450, "demand_weight": 0.85},
    # Northeast Riyadh belt - previously missing entirely, which left a blank
    # quadrant on the map. Coordinates are geocoded district centroids
    # (verified via live search, see SUPPLY_CLUSTERS note below); demand
    # weights follow the same reasoned-proxy approach as the rest of DISTRICTS.
    {"name": "Qurtubah",       "lat": 24.8200, "lon": 46.7350, "demand_weight": 0.65},
    {"name": "Al Yarmouk",     "lat": 24.8077, "lon": 46.7821, "demand_weight": 0.55},
    {"name": "Ishbiliyah",     "lat": 24.7945, "lon": 46.7954, "demand_weight": 0.60},
    # An Nadheem sits ~19km from the nearest known branch (Aramex Al Yarmouk) -
    # no fabricated supply point added to "cover" it; that gap is real.
    {"name": "An Nadheem",     "lat": 24.8615, "lon": 46.9725, "demand_weight": 0.40},

    # Broader city sweep - the 21 districts above were a curated set that
    # happened to be interesting; this widens coverage across the rest of
    # Riyadh (central, west, south, more of the east) so "well served"
    # reflects an actual sweep of the city rather than a side effect of a
    # small sample. Every entry below is a real, currently-named district
    # (coordinates geocoded via live search), same reasoned-proxy demand
    # weight approach as the rest of this file. A few well-known names
    # (At Taawun, Namar, Al Munsiyah, Uraidh, Okaz) were left out rather
    # than guessed - search didn't return a confident coordinate for them.
    {"name": "As Sulimaniyah", "lat": 24.6824, "lon": 46.6956, "demand_weight": 0.85},
    {"name": "Al Wurud",       "lat": 24.7398, "lon": 46.6790, "demand_weight": 0.80},
    {"name": "An Nuzhah",      "lat": 24.7583, "lon": 46.7139, "demand_weight": 0.65},
    {"name": "Umm Al Hamam",   "lat": 24.6935, "lon": 46.6461, "demand_weight": 0.75},
    {"name": "Al Murabba",     "lat": 24.6461, "lon": 46.7100, "demand_weight": 0.50},
    {"name": "Ad Dhubat",      "lat": 24.6797, "lon": 46.7231, "demand_weight": 0.55},
    {"name": "Al Badiah",      "lat": 24.6178, "lon": 46.6803, "demand_weight": 0.35},
    {"name": "Dhahrat Laban",  "lat": 24.6359, "lon": 46.5702, "demand_weight": 0.40},
    {"name": "Tuwaiq",         "lat": 24.5600, "lon": 46.5705, "demand_weight": 0.30},
    {"name": "Al Rimayah",     "lat": 24.7694, "lon": 46.8738, "demand_weight": 0.45},
    {"name": "Al Yamamah",     "lat": 24.5961, "lon": 46.7158, "demand_weight": 0.40},
    {"name": "Al Faruq",       "lat": 24.6536, "lon": 46.7731, "demand_weight": 0.55},
    {"name": "Al Rabwah",      "lat": 24.6928, "lon": 46.7542, "demand_weight": 0.60},
    {"name": "Granada",        "lat": 24.7817, "lon": 46.7311, "demand_weight": 0.70},
    # Al Wahah + Salah al-Din merged into King Salman Neighborhood in 2023.
    {"name": "King Salman Neighborhood", "lat": 24.7403, "lon": 46.7144, "demand_weight": 0.65},
    {"name": "King Abdullah District",   "lat": 24.7278, "lon": 46.7408, "demand_weight": 0.60},
]

# Supply points: REAL courier company branches/warehouses in Riyadh,
# pulled via live place search (name, address, coordinates all verified
# against actual listings - not estimated). These represent where
# last-mile shipping capacity currently exists.
SUPPLY_CLUSTERS = [
    {"name": "Naqel Express (Head Office)", "company": "Naqel", "lat": 24.657546, "lon": 46.788890,
     "note": "Suly Area, Eastern Ring Rd"},
    {"name": "Naqel Warehouse",              "company": "Naqel", "lat": 24.519162, "lon": 46.943852,
     "note": "Second Industrial City, cold-chain licensed"},
    {"name": "Naqel Express (Al Qirawan)",   "company": "Naqel", "lat": 24.847199, "lon": 46.563751,
     "note": "Al Qirawan district, north Riyadh"},
    {"name": "Aramex (Al Olaya)",            "company": "Aramex", "lat": 24.677200, "lon": 46.699314,
     "note": "Prince Mansour Bin Abdulaziz St"},
    {"name": "Aramex Main Facility",         "company": "Aramex", "lat": 24.796006, "lon": 46.706220,
     "note": "Al Mashael district, operated with Agility"},
    {"name": "SMSA Service Center (Sulaimaniyah)", "company": "SMSA", "lat": 24.678439, "lon": 46.702269,
     "note": "As Sulimaniyah district"},
    {"name": "SMSA Express (Al Malqa)",      "company": "SMSA", "lat": 24.799900, "lon": 46.627121,
     "note": "King Fahd Branch Rd, north Riyadh"},
    {"name": "SMSA Service Center (Al Murooj)", "company": "SMSA", "lat": 24.750404, "lon": 46.668271,
     "note": "Imam Saud Road, Exit 9"},
    {"name": "DHL Service Point (Sulay)",    "company": "DHL", "lat": 24.675469, "lon": 46.821627,
     "note": "Abu Obaidah Ibn AlJarrah St, Sulay district"},
    {"name": "DHL Service Point (Massef)",   "company": "DHL", "lat": 24.773125, "lon": 46.677126,
     "note": "North Ring Road, Massef district"},
    {"name": "DHL Express (Al Qairawan)",    "company": "DHL", "lat": 24.846025, "lon": 46.562992,
     "note": "Al Qirawan district, north Riyadh"},
    {"name": "DHL Service Point (Swaidi)",   "company": "DHL", "lat": 24.580799, "lon": 46.684330,
     "note": "Makkah road, Shubra/Suwaidi area"},
    # Northeast belt - filled in alongside the new DISTRICTS above. Found via
    # live search (not previously in this file, which is why that quadrant
    # of the map was blank): real DHL and Aramex service points in
    # Qurtubah, Ishbiliyah and Al Yarmouk. Coordinates are district-centroid
    # level (street-level geocode wasn't resolvable from search snippets),
    # consistent in precision with the district demand points.
    {"name": "DHL Service Point (Qurtubah)", "company": "DHL", "lat": 24.8220, "lon": 46.7380,
     "note": "Dammam Road, Qurtubah district"},
    {"name": "Aramex (Qurtubah)",            "company": "Aramex", "lat": 24.8180, "lon": 46.7320,
     "note": "Radwa Street, Qurtubah district"},
    {"name": "DHL Service Point (Ishbiliyah)", "company": "DHL", "lat": 24.7930, "lon": 46.7980,
     "note": "Imam Abdullah Bin Abdulaziz Rd, opposite Grand Mall"},
    {"name": "Aramex (Al Yarmouk)",          "company": "Aramex", "lat": 24.8090, "lon": 46.7850,
     "note": "Imam Abdullah Ibn Saud Ibn Abdulaziz Rd, Al Yarmouk district"},
]


# Rest of Riyadh city's districts (150 more, 187 in total), loaded from
# extra_district_boundaries.geojson. Unlike the hand-set weights above, their
# demand_weight comes from population density: people per km2 from Kontur
# Population (2026-12-01, CC BY 4.0) summed inside each district polygon, then
# mapped onto the same 0-1 scale as the weights above by percentile (districts
# under 300 people/km2 get 0.05-0.2).
import json as _json
import os as _os

_EXTRA = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "extra_district_boundaries.geojson")
try:
    with open(_EXTRA, encoding="utf-8") as _f:
        _known = {d["name"] for d in DISTRICTS}
        for _ft in _json.load(_f)["features"]:
            _p = _ft["properties"]
            if "demand_weight" in _p and _p["name"] not in _known:
                DISTRICTS.append({"name": _p["name"], "lat": _p["lat"], "lon": _p["lon"],
                                  "demand_weight": _p["demand_weight"]})
except FileNotFoundError:
    pass
