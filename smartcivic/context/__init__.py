"""
Context enrichment package: Geospatial and Environmental fusion.
"""
from .geo_enrichment import compute_proximity_penalty, haversine_distance_meters
from .environmental import compute_environmental_risk

__all__ = ["compute_proximity_penalty", "haversine_distance_meters", "compute_environmental_risk"]
