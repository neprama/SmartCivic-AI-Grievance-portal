"""
Geospatial Context Enrichment for Municipal Grievances.
Calculates proximity to vulnerable critical infrastructure (Hospitals, Schools, Transit Hubs)
and computes the spatial vulnerability penalty factor.
"""

import math
from typing import Dict, Any, Tuple
from smartcivic.config import CRITICAL_POIS, PUNE_WARDS


def haversine_distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Computes great-circle distance between two GPS coordinates in meters.
    """
    R = 6371000.0  # Earth radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2.0) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


def find_nearest_poi(lat: float, lon: float, category: str) -> Tuple[str, float]:
    """
    Finds the nearest POI within a given category and returns (poi_name, distance_meters).
    """
    pois = CRITICAL_POIS.get(category, [])
    if not pois:
        return ("Unknown", 99999.0)

    best_name = ""
    min_dist = float("inf")
    for poi in pois:
        d = haversine_distance_meters(lat, lon, poi["lat"], poi["lon"])
        if d < min_dist:
            min_dist = d
            best_name = poi["name"]
    return best_name, min_dist


def compute_proximity_penalty(lat: float, lon: float) -> Dict[str, Any]:
    """
    Computes distances to nearest hospital, school, and transit hub,
    and returns a composite spatial vulnerability penalty P_critical in [0, 1].

    Vulnerability decay logic:
    - Hospitals: Critical radius = 150m (weight = 0.45)
    - Schools: Critical radius = 100m (weight = 0.35)
    - Transit Hubs: Critical radius = 200m (weight = 0.20)
    """
    h_name, h_dist = find_nearest_poi(lat, lon, "hospitals")
    s_name, s_dist = find_nearest_poi(lat, lon, "schools")
    t_name, t_dist = find_nearest_poi(lat, lon, "transit_hubs")

    # Exponential / Sigmoidal distance decay into [0, 1]
    # d <= 50m -> ~1.0; d >= 800m -> ~0.05
    def decay_factor(dist: float, half_life: float) -> float:
        return math.exp(-0.693 * (dist / half_life))

    h_score = decay_factor(h_dist, half_life=150.0)
    s_score = decay_factor(s_dist, half_life=100.0)
    t_score = decay_factor(t_dist, half_life=200.0)

    p_critical = (0.45 * h_score) + (0.35 * s_score) + (0.20 * t_score)
    p_critical = min(1.0, max(0.0, p_critical))

    # Identify nearest ward
    nearest_ward = list(PUNE_WARDS.keys())[0]
    min_ward_dist = float("inf")
    for ward_name, meta in PUNE_WARDS.items():
        w_dist = haversine_distance_meters(lat, lon, meta["center"][0], meta["center"][1])
        if w_dist < min_ward_dist:
            min_ward_dist = w_dist
            nearest_ward = ward_name

    return {
        "ward": nearest_ward,
        "nearest_hospital": h_name,
        "dist_hospital_m": round(h_dist, 1),
        "nearest_school": s_name,
        "dist_school_m": round(s_dist, 1),
        "nearest_transit": t_name,
        "dist_transit_m": round(t_dist, 1),
        "hospital_vulnerability": round(h_score, 3),
        "school_vulnerability": round(s_score, 3),
        "transit_vulnerability": round(t_score, 3),
        "p_critical": round(p_critical, 4)
    }
