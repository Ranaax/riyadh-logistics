"""
Gap Score Engine.

Deterministic geospatial scoring - deliberately NOT delegated to an LLM.
score = demand_weight * distance_to_nearest_supply_km
Higher score = higher-demand area that is farther from existing logistics
supply -> stronger candidate for a new micro-fulfillment site.

Coverage vs. capacity split
----------------------------
A single multiplicative score conflates two different business questions:
"where is there no coverage at all" and "where is an existing branch
probably undersized for local demand". A low-demand exurb far from any
branch (e.g. Dirab) and a dense, high-demand core district a few km from
a branch (e.g. King Fahd) can land on the same score even though they call
for different actions - one needs a first branch, the other needs more
capacity at a branch that already exists.

So every district/point is classified:
  - "coverage_gap":         distance_km > SERVICE_RADIUS_KM AND demand_weight
                             >= LOW_DEMAND_THRESHOLD -> no branch within a
                             reasonable service radius, and enough demand to
                             justify one; candidate for a brand-new site.
                             Ranked by gap_score (demand_weight x distance).
  - "low_priority":         distance_km > SERVICE_RADIUS_KM but demand_weight
                             is below LOW_DEMAND_THRESHOLD -> genuinely far
                             from any branch, but too thin to act on now.
                             Kept as its own category rather than folded into
                             coverage_gap or well_served, since it's neither:
                             a store won't open where there's no demand just
                             because the nearest branch is far.
  - "capacity_opportunity": within SERVICE_RADIUS_KM but demand_weight is
                             high -> already reachable, but demand likely
                             exceeds what one branch can efficiently serve;
                             candidate for added capacity, not a new site.
                             Ranked by demand_weight, not gap_score, since
                             distance isn't the signal here.
  - "well_served":          within radius and not high-demand -> no action.

Pure Python + pandas only (no geopandas/shapely) - avoids the native
GDAL/Fiona/pyproj binaries that geopandas needs, which are a common source
of install failures on Windows. We only ever need point distances here,
so a plain haversine formula is all the "geospatial" math requires.
"""
import math
import pandas as pd
from data.riyadh_geo import DISTRICTS, SUPPLY_CLUSTERS

# A district/point farther than this from the nearest branch is treated as
# having no real coverage (typical last-mile/pickup convenience radius).
SERVICE_RADIUS_KM = 5.0

# Within the service radius, a demand_weight at/above this is high enough
# that the existing single branch is likely undersized for local demand.
HIGH_DEMAND_THRESHOLD = 0.75

# Beyond the service radius, a demand_weight below this isn't enough to
# justify a new site on its own - being far from a branch doesn't matter if
# there's barely any demand there in the first place.
LOW_DEMAND_THRESHOLD = 0.35


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in km between two lat/lon points."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def nearest_supply_cluster(lat, lon, clusters=None):
    """Return (cluster_dict, distance_km) of the closest known logistics cluster.

    `clusters` defaults to the full SUPPLY_CLUSTERS list; pass a filtered
    subset (e.g. one company's branches only) to score against that
    network instead of the combined one.
    """
    clusters = SUPPLY_CLUSTERS if clusters is None else clusters
    best, best_dist = None, float("inf")
    for c in clusters:
        d = haversine_km(lat, lon, c["lat"], c["lon"])
        if d < best_dist:
            best, best_dist = c, d
    return best, best_dist


def nearest_supply(lat, lon, clusters=None):
    """Return (name, distance_km) of the closest known logistics cluster."""
    c, dist = nearest_supply_cluster(lat, lon, clusters)
    return (c["name"] if c else None), dist


def _bearing_deg(lat1, lon1, lat2, lon2):
    """Compass bearing (deg) from point 1 to point 2."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def _offset_point(lat, lon, bearing_deg, distance_km):
    """Point `distance_km` from (lat, lon) along `bearing_deg`."""
    r = 6371.0
    br = math.radians(bearing_deg)
    lat1 = math.radians(lat)
    lon1 = math.radians(lon)
    d_r = distance_km / r
    lat2 = math.asin(math.sin(lat1) * math.cos(d_r) + math.cos(lat1) * math.sin(d_r) * math.cos(br))
    lon2 = lon1 + math.atan2(
        math.sin(br) * math.sin(d_r) * math.cos(lat1),
        math.cos(d_r) - math.sin(lat1) * math.sin(lat2),
    )
    return math.degrees(lat2), math.degrees(lon2)


# How far past the district point to push the candidate-site pin, continuing
# along the line from the nearest branch through the district - i.e. further
# into the underserved side. Not a claim about a specific real parcel; it's a
# simple, defensible heuristic (push away from existing coverage) to give
# coverage-gap districts a distinct, visually separate marker instead of
# stacking a second pin exactly on top of the demand-point circle.
CANDIDATE_OFFSET_KM = 1.2


def candidate_site(district_lat, district_lon, nearest_lat, nearest_lon, offset_km=CANDIDATE_OFFSET_KM):
    """Proposed new-site point: `offset_km` beyond the district, continuing
    away from the nearest existing branch."""
    bearing = _bearing_deg(nearest_lat, nearest_lon, district_lat, district_lon)
    return _offset_point(district_lat, district_lon, bearing, offset_km)


# Reference point for the zone split (roughly Riyadh's center, same point
# the map defaults to). A district within CENTRAL_RADIUS_KM of it is "Central";
# otherwise it's bucketed into a compass quadrant. Used as the "location"
# filter on the candidate-sites tab.
ZONE_CENTER = (24.71, 46.68)
CENTRAL_RADIUS_KM = 3.0

ZONES = ["Central", "North-East", "North-West", "South-East", "South-West"]


def zone_for(lat, lon):
    """Bucket a point into a city zone: Central, or a compass quadrant."""
    if haversine_km(lat, lon, *ZONE_CENTER) <= CENTRAL_RADIUS_KM:
        return "Central"
    ns = "North" if lat >= ZONE_CENTER[0] else "South"
    ew = "East" if lon >= ZONE_CENTER[1] else "West"
    return f"{ns}-{ew}"


def classify(distance_km, demand_weight):
    """Bucket a district/point into coverage_gap / low_priority / capacity_opportunity / well_served."""
    if distance_km > SERVICE_RADIUS_KM:
        return "coverage_gap" if demand_weight >= LOW_DEMAND_THRESHOLD else "low_priority"
    if demand_weight >= HIGH_DEMAND_THRESHOLD:
        return "capacity_opportunity"
    return "well_served"


_CATEGORY_ORDER = {"coverage_gap": 0, "capacity_opportunity": 1, "well_served": 2, "low_priority": 3}


def compute_gap_scores(clusters=None):
    """Compute gap score + category for every district. Returns a pandas DataFrame.

    `clusters` optionally restricts the supply network considered (see
    `nearest_supply`), letting the map be filtered to a single company.
    """
    rows = []
    for d in DISTRICTS:
        nearest_cluster, dist_km = nearest_supply_cluster(d["lat"], d["lon"], clusters)
        score = d["demand_weight"] * dist_km
        category = classify(dist_km, d["demand_weight"])
        cand_lat = cand_lon = None
        if category == "coverage_gap" and nearest_cluster is not None:
            cand_lat, cand_lon = candidate_site(
                d["lat"], d["lon"], nearest_cluster["lat"], nearest_cluster["lon"]
            )
        rows.append({
            "name": d["name"],
            "lat": d["lat"],
            "lon": d["lon"],
            "demand_weight": d["demand_weight"],
            "nearest_supply": nearest_cluster["name"] if nearest_cluster else None,
            "distance_km": round(dist_km, 1),
            "gap_score": round(score, 2),
            "category": category,
            "zone": zone_for(d["lat"], d["lon"]),
            "candidate_lat": cand_lat,
            "candidate_lon": cand_lon,
        })
    df = pd.DataFrame(rows)
    # Rank within category: coverage gaps by gap_score (distance-driven),
    # capacity opportunities by demand_weight (distance isn't the signal).
    rank_value = df.apply(
        lambda r: r["gap_score"] if r["category"] != "capacity_opportunity" else r["demand_weight"],
        axis=1,
    )
    df = (
        df.assign(_cat_order=df["category"].map(_CATEGORY_ORDER), _rank_value=rank_value)
        .sort_values(["_cat_order", "_rank_value"], ascending=[True, False])
        .drop(columns=["_cat_order", "_rank_value"])
        .reset_index(drop=True)
    )
    return df


def compute_gap_score_for_point(lat, lon, demand_weight=0.7):
    """
    Agent-callable tool: score an arbitrary candidate lat/lon
    (e.g. a proposed new site) rather than only the predefined districts.
    """
    nearest_cluster, dist_km = nearest_supply_cluster(lat, lon)
    score = demand_weight * dist_km
    category = classify(dist_km, demand_weight)
    result = {
        "lat": lat, "lon": lon,
        "demand_weight": demand_weight,
        "nearest_supply": nearest_cluster["name"] if nearest_cluster else None,
        "distance_km": round(dist_km, 1),
        "gap_score": round(score, 2),
        "category": category,
        "zone": zone_for(lat, lon),
    }
    if category == "coverage_gap" and nearest_cluster is not None:
        cand_lat, cand_lon = candidate_site(lat, lon, nearest_cluster["lat"], nearest_cluster["lon"])
        result["candidate_lat"], result["candidate_lon"] = cand_lat, cand_lon
    return result


# ---------------------------------------------------------------------------
# Recommended new sites
# ---------------------------------------------------------------------------
# Every coverage_gap district doesn't need its own site: one site reaches every
# district centre within SERVICE_RADIUS_KM. recommend_sites() picks sites
# greedily - each round, the district centre whose 5km reach covers the most
# still-uncovered people - and stops once the next site would reach fewer than
# MIN_SITE_PEOPLE. Population per district is from data/district_population.json
# (Kontur Population 2026-12-01, CC BY 4.0, summed inside each district polygon).
import json as _json
import os as _os

_POP_PATH = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "data", "district_population.json")
try:
    with open(_POP_PATH, encoding="utf-8") as _f:
        POPULATION = _json.load(_f)
except FileNotFoundError:
    POPULATION = {}

# Mostly non-residential areas: the population grid still assigns people here,
# so they're left out of both the people counted and the possible site spots.
NOT_RESIDENTIAL = {"King Khalid International Airport", "2nd Industrial City", "King Abdullah City For Energy"}

MIN_SITE_PEOPLE = 25000


def recommend_sites(clusters=None, min_people=MIN_SITE_PEOPLE, radius_km=SERVICE_RADIUS_KM):
    """Returns (DataFrame of ranked sites, total uncovered people)."""
    df = compute_gap_scores(clusters)
    gaps = df[(df["category"] == "coverage_gap") & (~df["name"].isin(NOT_RESIDENTIAL))]
    uncovered = {r["name"]: (r["lat"], r["lon"], POPULATION.get(r["name"], 0)) for _, r in gaps.iterrows()}
    total = sum(p for _, _, p in uncovered.values())
    candidates = [(d["name"], d["lat"], d["lon"]) for d in DISTRICTS if d["name"] not in NOT_RESIDENTIAL]
    sites, reached = [], 0
    while uncovered:
        best = None
        for name, lat, lon in candidates:
            covered = [n for n, (la, lo, _) in uncovered.items() if haversine_km(lat, lon, la, lo) <= radius_km]
            people = sum(uncovered[n][2] for n in covered)
            if best is None or people > best[0]:
                best = (people, name, lat, lon, covered)
        people, name, lat, lon, covered = best
        if people < min_people:
            break
        reached += people
        sites.append({
            "rank": len(sites) + 1,
            "site": name,
            "lat": lat,
            "lon": lon,
            "covers": sorted(covered, key=lambda n: -uncovered[n][2]),
            "people": int(people),
            "cumulative_share": round(reached / total, 3) if total else 0.0,
        })
        for n in covered:
            del uncovered[n]
    return pd.DataFrame(sites), int(total)


if __name__ == "__main__":
    df = compute_gap_scores()
    print(df[["name", "demand_weight", "nearest_supply", "distance_km", "gap_score", "category"]].to_string(index=False))
