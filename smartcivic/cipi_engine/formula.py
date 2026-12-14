"""
CIPI (Civic Infrastructure Priority Index) Mathematical Formulation.
Provides the deterministic ground-truth multi-criteria scoring algorithm.
"""

from typing import Dict, Any
from smartcivic.config import CIPI_WEIGHTS, PRIORITY_TIERS, DEFECT_CLASSES


def calculate_analytical_cipi(
    defect_severity: float,       # S_defect in [0, 1]
    proximity_penalty: float,     # P_critical in [0, 1]
    traffic_density: float,       # T_traffic in [0, 1]
    weather_risk: float,          # W_weather in [0, 1]
    complaint_velocity: float,    # V_complaint in [0, 1]
    inherent_hazard: float        # R_hazard in [0, 1]
) -> Dict[str, Any]:
    """
    Computes CIPI in [0, 100] using multi-attribute utility theory:
    CIPI = 100 * sum(w_i * f_i)
    """
    w = CIPI_WEIGHTS

    component_scores = {
        "defect_severity_pts": round(100.0 * w["defect_severity"] * defect_severity, 2),
        "proximity_penalty_pts": round(100.0 * w["proximity_penalty"] * proximity_penalty, 2),
        "traffic_density_pts": round(100.0 * w["traffic_density"] * traffic_density, 2),
        "weather_risk_pts": round(100.0 * w["weather_risk"] * weather_risk, 2),
        "complaint_aging_pts": round(100.0 * w["complaint_aging"] * complaint_velocity, 2),
        "inherent_hazard_pts": round(100.0 * w["inherent_hazard"] * inherent_hazard, 2),
    }

    raw_cipi = sum(component_scores.values())
    # Bounded safely between 0.0 and 100.0
    final_cipi = round(min(100.0, max(0.0, raw_cipi)), 1)

    # Determine priority tier
    assigned_tier = "LOW"
    tier_meta = PRIORITY_TIERS["LOW"]
    for tier_name in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
        if final_cipi >= PRIORITY_TIERS[tier_name]["min"]:
            assigned_tier = tier_name
            tier_meta = PRIORITY_TIERS[tier_name]
            break

    return {
        "cipi_score": final_cipi,
        "priority_tier": assigned_tier,
        "badge_color": tier_meta["color"],
        "sla_target_hours": tier_meta["sla_hours"],
        "breakdown": component_scores
    }
