"""
Natural Language Justification Synthesizer.
Translates mathematical SHAP attributions into actionable, transparent explanations
for municipal ward officers, engineers, and public stakeholders.
"""

from typing import Dict, Any, List


def generate_civic_narrative(
    complaint_data: Dict[str, Any],
    explanation: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Transforms quantitative XAI feature attributions into an executive narrative.
    """
    cipi = explanation["predicted_cipi"]
    attributions = explanation["attributions"]
    tier = complaint_data.get("priority_tier", "MEDIUM")
    defect_label = complaint_data.get("defect_label", "Defect")
    ward = complaint_data.get("ward", "Pune Central")
    sla = complaint_data.get("sla_hours", 24)

    # Top drivers increasing priority
    positive_drivers = [a for a in attributions if a["shap_impact"] > 0][:3]
    # Mitigating factors reducing priority
    negative_drivers = [a for a in attributions if a["shap_impact"] < 0][:2]

    # Narrative generation
    headline = f"{tier} PRIORITY GRIEVANCE (CIPI: {cipi}/100)"

    bullet_points = []
    for d in positive_drivers:
        feature = d["feature"]
        impact = d["shap_impact"]
        val = d["actual_value"]

        if feature == "dist_hospital_m":
            hosp = complaint_data.get("nearest_hospital", "Hospital")
            bullet_points.append(
                f"🚑 Critical Health Infrastructure: Located only {int(val)}m from {hosp}, creating emergency ambulance transit risk (+{impact} pts)."
            )
        elif feature == "dist_school_m":
            sch = complaint_data.get("nearest_school", "School")
            bullet_points.append(
                f"🎒 School Zone Proximity: Located {int(val)}m from {sch}, endangering student pedestrian safety (+{impact} pts)."
            )
        elif feature == "defect_severity":
            bullet_points.append(
                f"🔍 Physical Defect Magnitude: Computer Vision detected substantial structural damage severity of {int(val * 100)}% (+{impact} pts)."
            )
        elif feature == "inherent_hazard":
            bullet_points.append(
                f"⚠️ High Inherent Hazard: Classified as '{defect_label}' with high immediate accident fatality potential (+{impact} pts)."
            )
        elif feature == "weather_risk_score":
            w_cond = complaint_data.get("weather_condition", "Monsoon").replace("_", " ").title()
            bullet_points.append(
                f"🌧️ Environmental Accelerator: Active weather ({w_cond}) significantly accelerates structural erosion and hydroplaning hazards (+{impact} pts)."
            )
        elif feature == "traffic_density_score":
            bullet_points.append(
                f"🚗 High Traffic Corridor: Heavy vehicular density during peak hours compounds bottleneck and accident probability (+{impact} pts)."
            )
        elif feature == "complaint_velocity_score":
            days = complaint_data.get("days_open", 1)
            upvotes = complaint_data.get("upvotes", 0)
            bullet_points.append(
                f"📈 Public Escalation: Grievance pending for {days} days with {upvotes} citizen reports (+{impact} pts)."
            )
        else:
            bullet_points.append(f"📌 {d['label']}: Contributed +{impact} points to priority score.")

    mitigating_notes = []
    for d in negative_drivers:
        mitigating_notes.append(f"• {d['label']} reduced urgency by {abs(d['shap_impact'])} pts (lower risk baseline).")

    action_directive = (
        f"Active grievance under {ward} Ward jurisdiction. "
        f"Review priority SLA: {sla} hours."
    )

    return {
        "headline": headline,
        "key_drivers": bullet_points,
        "mitigating_factors": mitigating_notes,
        "action_directive": action_directive,
        "plain_text_summary": f"{headline}\n" + "\n".join(bullet_points) + f"\n\nDirective: {action_directive}"
    }
