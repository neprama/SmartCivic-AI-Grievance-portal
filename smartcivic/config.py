"""
SmartCivic AI Configuration & Domain Anchors.
Includes municipal wards, critical POI coordinates for Pune, and model hyperparameters.
"""

from dataclasses import dataclass
from typing import Dict, List, Tuple

# Pune City Center Anchor
PUNE_CENTER = (18.5204, 73.8567)

# Municipal Administrative Wards in Pune with bounding centers & jurisdiction zones
PUNE_WARDS = {
    "Kothrud - Bavdhan": {"center": (18.5074, 73.8077), "zone": "Zone 2 (West)", "officer": "Er. R. S. Kulkarni"},
    "Shivajinagar - Ghole Road": {"center": (18.5314, 73.8446), "zone": "Zone 1 (Central)", "officer": "Er. A. V. Joshi"},
    "Aundh - Baner": {"center": (18.5580, 73.8075), "zone": "Zone 1 (North-West)", "officer": "Er. M. T. Gaikwad"},
    "Viman Nagar - Wadgaon Sheri": {"center": (18.5679, 73.9143), "zone": "Zone 4 (East)", "officer": "Er. P. B. Shinde"},
    "Hadapsar - Mundhwa": {"center": (18.5089, 73.9259), "zone": "Zone 5 (South-East)", "officer": "Er. K. N. Patil"},
    "Swargate - Sahakarnagar": {"center": (18.5018, 73.8636), "zone": "Zone 3 (South)", "officer": "Er. S. M. Deshmukh"},
    "Warje - Karvenagar": {"center": (18.4862, 73.7997), "zone": "Zone 2 (South-West)", "officer": "Er. V. K. Jagtap"},
    "Kalyani Nagar - Yerawada": {"center": (18.5529, 73.8996), "zone": "Zone 4 (North-East)", "officer": "Er. S. N. More"},
    "Katraj - Dhankawadi": {"center": (18.4575, 73.8553), "zone": "Zone 3 (Far South)", "officer": "Er. A. R. Bhosale"},
    "Bibwewadi": {"center": (18.4789, 73.8682), "zone": "Zone 3 (South-Central)", "officer": "Er. H. P. Jadhav"},
    "Sinhagad Road - Vadgaon": {"center": (18.4721, 73.8242), "zone": "Zone 3 (South-West)", "officer": "Er. S. T. Shinde"},
    "Kasba - Vishrambaugwada": {"center": (18.5196, 73.8553), "zone": "Zone 2 (Central Heritage)", "officer": "Er. D. R. Pawar"},
    "Bhavani Peth": {"center": (18.5126, 73.8711), "zone": "Zone 2 (Old City)", "officer": "Er. N. S. Shirole"},
    "Dhole Patil Road": {"center": (18.5358, 73.8824), "zone": "Zone 4 (East-Central)", "officer": "Er. U. M. Chavan"},
    "Kondhwa - Yewalewadi": {"center": (18.4735, 73.8941), "zone": "Zone 5 (South-East)", "officer": "Er. P. G. Tambe"},
}

# Critical POIs with high public vulnerability
CRITICAL_POIS: Dict[str, List[Dict[str, any]]] = {
    "hospitals": [
        {"name": "Sassoon General Hospital", "lat": 18.5259, "lon": 73.8732, "type": "tertiary_hospital"},
        {"name": "Deenanath Mangeshkar Hospital", "lat": 18.5005, "lon": 73.8340, "type": "super_specialty"},
        {"name": "Jehangir Hospital", "lat": 18.5303, "lon": 73.8778, "type": "hospital"},
        {"name": "Poona Hospital & Research Centre", "lat": 18.5135, "lon": 73.8447, "type": "hospital"},
        {"name": "Sahyadri Super Speciality Hospital Deccan", "lat": 18.5168, "lon": 73.8345, "type": "hospital"},
    ],
    "schools": [
        {"name": "Fergusson College Campus", "lat": 18.5236, "lon": 73.8402, "type": "educational"},
        {"name": "COEP Technological University", "lat": 18.5298, "lon": 73.8565, "type": "university"},
        {"name": "Symbiosis Institute SB Road", "lat": 18.5323, "lon": 73.8298, "type": "educational"},
        {"name": "St. Vincent's High School", "lat": 18.5087, "lon": 73.8789, "type": "school"},
        {"name": "Brihan Maharashtra College of Commerce (BMCC)", "lat": 18.5255, "lon": 73.8322, "type": "college"},
    ],
    "transit_hubs": [
        {"name": "Pune Railway Station", "lat": 18.5284, "lon": 73.8744, "type": "railway_hub"},
        {"name": "Swargate Bus Terminal & Metro", "lat": 18.5015, "lon": 73.8598, "type": "bus_metro_hub"},
        {"name": "Shivajinagar Bus & Railway Station", "lat": 18.5328, "lon": 73.8529, "type": "transit_hub"},
        {"name": "Pune Airport (Viman Nagar)", "lat": 18.5822, "lon": 73.9197, "type": "airport"},
    ]
}

# Defect Classification, Inherent Hazard Weight (0 to 1), and Repair Crew specs
DEFECT_CLASSES = {
    "open_manhole": {
        "label": "Open Manhole / Chamber",
        "hazard_weight": 0.95,
        "crew_type": "Drainage & Emergency Rapid Response",
        "base_repair_hours": 3.5,
        "primary_risk": "High fatality risk for pedestrians and two-wheelers"
    },
    "pothole": {
        "label": "Road Pothole / Crater",
        "hazard_weight": 0.75,
        "crew_type": "Road Maintenance & Asphalt Patch Crew",
        "base_repair_hours": 6.0,
        "primary_risk": "Traffic bottleneck and vehicular accident hazard"
    },
    "water_leak": {
        "label": "Major Pipeline / Water Supply Leak",
        "hazard_weight": 0.65,
        "crew_type": "Water Supply & Sewerage Engineering Unit",
        "base_repair_hours": 8.0,
        "primary_risk": "Pavement erosion, potable water wastage, and road collapse"
    },
    "garbage_overflow": {
        "label": "Garbage Overflow / Illegal Dumping",
        "hazard_weight": 0.45,
        "crew_type": "Solid Waste Management Crew",
        "base_repair_hours": 4.0,
        "primary_risk": "Sanitation crisis and biological hazard"
    },
    "damaged_footpath": {
        "label": "Broken Footpath / Pedestrian Kerb",
        "hazard_weight": 0.40,
        "crew_type": "Civil Works & Masonry Unit",
        "base_repair_hours": 12.0,
        "primary_risk": "Pedestrian trip hazard and forced road-walking"
    },
    "street_light_out": {
        "label": "Non-functional Street Light",
        "hazard_weight": 0.50,
        "crew_type": "Electrical Maintenance Division",
        "base_repair_hours": 2.5,
        "primary_risk": "Night-time collision and crime vulnerability"
    }
}

# CIPI Mathematical Weights (sum = 1.0)
CIPI_WEIGHTS = {
    "defect_severity": 0.28,    # Computer Vision detected severity S_defect
    "proximity_penalty": 0.24,  # Distance to Hospitals / Schools / Transit
    "traffic_density": 0.18,    # Peak hour & road hierarchy
    "weather_risk": 0.12,       # Precipitation hazard multiplier
    "complaint_aging": 0.10,    # Days pending & citizen velocity
    "inherent_hazard": 0.08     # Catastrophic severity (e.g. open manhole)
}

# Priority Tier Thresholds
PRIORITY_TIERS = {
    "CRITICAL": {"min": 80.0, "color": "#E53E3E", "sla_hours": 12},
    "HIGH": {"min": 65.0, "color": "#DD6B20", "sla_hours": 24},
    "MEDIUM": {"min": 45.0, "color": "#D69E2E", "sla_hours": 48},
    "LOW": {"min": 0.0, "color": "#38A169", "sla_hours": 96},
}
