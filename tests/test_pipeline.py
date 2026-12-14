"""
End-to-End Integration and Pipeline Tests.
Tests image defect detection, context enrichment, CIPI prediction, SHAP attribution, and narrative generation.
"""

import unittest
import pandas as pd
from smartcivic.vision.defect_detector import DefectDetector
from smartcivic.context.geo_enrichment import compute_proximity_penalty
from smartcivic.context.environmental import compute_environmental_risk
from smartcivic.cipi_engine.predictor import CIPILearner
from smartcivic.cipi_engine.trainer import FEATURE_COLUMNS, train_and_benchmark_models
from smartcivic.xai.explainer import CivicXAIExplainer
from smartcivic.xai.narrative import generate_civic_narrative


class TestSmartCivicPipeline(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Train or ensure model is ready
        cls.learner = CIPILearner()
        cls.detector = DefectDetector()
        cls.explainer = CivicXAIExplainer(cls.learner.model, FEATURE_COLUMNS)

    def test_vision_pipeline(self):
        """Test defect image generation, contour detection, and severity extraction."""
        img = DefectDetector.generate_synthetic_defect_image(defect_class="pothole")
        res = self.detector.analyze_image(img, hint_defect_class="pothole")
        self.assertEqual(res.defect_class, "pothole")
        self.assertGreater(res.defect_severity_score, 0.1)
        self.assertLessEqual(res.defect_severity_score, 1.0)
        self.assertGreater(len(res.bounding_boxes), 0)

    def test_end_to_end_flow(self):
        """Test complete flow from citizen complaint to SHAP explanation."""
        # 1. Synthesize image & run CV
        img = DefectDetector.generate_synthetic_defect_image(defect_class="open_manhole")
        cv_res = self.detector.analyze_image(img, hint_defect_class="open_manhole")

        # 2. Contextualize near Sassoon Hospital
        lat, lon = 18.5262, 73.8735
        geo_ctx = compute_proximity_penalty(lat, lon)
        env_ctx = compute_environmental_risk(
            road_type="arterial",
            is_peak_hour=True,
            traffic_density_raw=0.9,
            weather_condition="heavy_rain_monsoon",
            days_open=3,
            upvotes=25
        )

        # 3. Predict CIPI
        feat_dict = {
            "defect_severity": cv_res.defect_severity_score,
            "p_critical": geo_ctx["p_critical"],
            "dist_hospital_m": geo_ctx["dist_hospital_m"],
            "dist_school_m": geo_ctx["dist_school_m"],
            "dist_transit_m": geo_ctx["dist_transit_m"],
            "traffic_density_score": env_ctx["traffic_density_score"],
            "weather_risk_score": env_ctx["weather_risk_score"],
            "complaint_velocity_score": env_ctx["complaint_velocity_score"],
            "inherent_hazard": cv_res.inherent_hazard,
            "is_peak_hour": 1,
            "days_open": 3,
            "upvotes": 25
        }

        pred_res = self.learner.predict_one(feat_dict)
        self.assertGreaterEqual(pred_res["predicted_cipi"], 0.0)
        self.assertLessEqual(pred_res["predicted_cipi"], 100.0)
        self.assertIn(pred_res["priority_tier"], ["CRITICAL", "HIGH", "MEDIUM", "LOW"])

        # 4. Explain with TreeSHAP
        xai_res = self.explainer.explain_instance(pred_res["feature_dataframe"])
        self.assertGreater(len(xai_res["attributions"]), 0)

        # 5. Narrative Synthesis
        complaint_meta = {
            "complaint_id": "PMC-TEST-001",
            "ward": geo_ctx["ward"],
            "defect_label": cv_res.label,
            "crew_type": "Rapid Response Crew",
            "sla_hours": pred_res["sla_hours"],
            "priority_tier": pred_res["priority_tier"],
            "nearest_hospital": geo_ctx["nearest_hospital"],
            "nearest_school": geo_ctx["nearest_school"],
            "weather_condition": "heavy_rain_monsoon",
            "days_open": 3,
            "upvotes": 25
        }
        narrative = generate_civic_narrative(complaint_meta, xai_res)
        self.assertIn("PRIORITY", narrative["headline"])
        self.assertGreater(len(narrative["key_drivers"]), 0)


if __name__ == "__main__":
    unittest.main()
