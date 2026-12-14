"""
Unit tests for CIPI Mathematical Formulation and Invariants.
"""

import unittest
from smartcivic.cipi_engine.formula import calculate_analytical_cipi
from smartcivic.context.geo_enrichment import (
    haversine_distance_meters, compute_proximity_penalty, find_nearest_poi
)


class TestCIPIFormulation(unittest.TestCase):

    def test_cipi_bounds(self):
        """Verify CIPI score is strictly within [0, 100]."""
        # Worst case scenario
        res_max = calculate_analytical_cipi(
            defect_severity=1.0,
            proximity_penalty=1.0,
            traffic_density=1.0,
            weather_risk=1.0,
            complaint_velocity=1.0,
            inherent_hazard=1.0
        )
        self.assertLessEqual(res_max["cipi_score"], 100.0)
        self.assertEqual(res_max["priority_tier"], "CRITICAL")

        # Best case scenario
        res_min = calculate_analytical_cipi(
            defect_severity=0.0,
            proximity_penalty=0.0,
            traffic_density=0.0,
            weather_risk=0.0,
            complaint_velocity=0.0,
            inherent_hazard=0.0
        )
        self.assertGreaterEqual(res_min["cipi_score"], 0.0)
        self.assertEqual(res_min["priority_tier"], "LOW")

    def test_monotonicity_defect_severity(self):
        """Increasing defect severity must strictly increase CIPI score."""
        res_low = calculate_analytical_cipi(0.2, 0.5, 0.5, 0.5, 0.5, 0.5)
        res_high = calculate_analytical_cipi(0.8, 0.5, 0.5, 0.5, 0.5, 0.5)
        self.assertGreater(res_high["cipi_score"], res_low["cipi_score"])

    def test_haversine_distance(self):
        """Verify haversine distance gives accurate ground distances."""
        # Distance between Sassoon Hospital (18.5259, 73.8732) and Pune Station (18.5284, 73.8744) ~ 300m
        dist = haversine_distance_meters(18.5259, 73.8732, 18.5284, 73.8744)
        self.assertGreater(dist, 200)
        self.assertLess(dist, 450)

    def test_proximity_penalty_near_hospital(self):
        """Locations immediately adjacent to hospitals must have high spatial penalty."""
        # Location right at Sassoon Hospital
        pen_near = compute_proximity_penalty(18.5259, 73.8732)
        # Location far away in outskirts
        pen_far = compute_proximity_penalty(18.4200, 73.7200)
        self.assertGreater(pen_near["p_critical"], pen_far["p_critical"])
        self.assertLess(pen_near["dist_hospital_m"], 50)


if __name__ == "__main__":
    unittest.main()
