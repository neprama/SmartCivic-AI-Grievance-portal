"""
Environmental & Traffic Context Enrichment.
Calculates weather hazard multiplier, traffic density factors, and citizen velocity.
"""

from typing import Dict, Any

ROAD_TYPE_MULTIPLIERS = {
    "arterial": 1.00,       # Major arterial roads, highways, bridges (e.g., JM Road, FC Road, Karve Road)
    "sub_arterial": 0.80,   # Connecting commercial thoroughfares
    "collector": 0.60,      # Neighborhood distributors
    "residential": 0.40     # Internal colony lanes
}

WEATHER_SEVERITY_MAP = {
    "heavy_rain_monsoon": 1.00,  # Flooding/hydroplaning risk, pothole expansion
    "moderate_rain": 0.75,
    "light_rain_drizzle": 0.45,
    "overcast": 0.20,
    "clear_dry": 0.10
}


def compute_environmental_risk(
    road_type: str = "arterial",
    is_peak_hour: bool = True,
    traffic_density_raw: float = 0.75,
    weather_condition: str = "heavy_rain_monsoon",
    days_open: int = 2,
    upvotes: int = 5
) -> Dict[str, Any]:
    """
    Computes traffic density score, weather risk score, and complaint velocity factor.
    All normalized into [0, 1].
    """
    road_mult = ROAD_TYPE_MULTIPLIERS.get(road_type.lower(), 0.60)
    peak_mult = 1.25 if is_peak_hour else 0.85
    traffic_score = min(1.0, max(0.0, traffic_density_raw * road_mult * peak_mult))

    weather_score = WEATHER_SEVERITY_MAP.get(weather_condition.lower(), 0.20)

    # Complaint aging & velocity factor (asymptotic approach to 1.0)
    # Aging penalty grows with days_open; report velocity with upvotes
    aging_factor = 1.0 - (1.0 / (1.0 + 0.25 * days_open))
    velocity_factor = min(1.0, upvotes / 20.0)
    complaint_velocity = min(1.0, 0.6 * aging_factor + 0.4 * velocity_factor)

    return {
        "road_type": road_type,
        "is_peak_hour": is_peak_hour,
        "traffic_density_score": round(traffic_score, 4),
        "weather_condition": weather_condition,
        "weather_risk_score": round(weather_score, 4),
        "days_open": days_open,
        "upvotes": upvotes,
        "complaint_velocity_score": round(complaint_velocity, 4)
    }
