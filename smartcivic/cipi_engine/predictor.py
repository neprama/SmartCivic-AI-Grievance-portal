"""
CIPI Prediction Service.
Loads the trained ML regressor and provides fast real-time scoring for municipal grievances.
"""

import os
import json
import joblib
from typing import Dict, Any
import numpy as np
import pandas as pd

from smartcivic.cipi_engine.trainer import FEATURE_COLUMNS, train_and_benchmark_models
from smartcivic.config import PRIORITY_TIERS


class CIPILearner:
    """
    Inference service for CIPI prediction using the trained ML model.
    """

    def __init__(self, model_dir: str = "smartcivic/cipi_engine/models"):
        self.model_dir = model_dir
        self.model_path = os.path.join(model_dir, "best_cipi_model.joblib")
        self.model = None
        self._ensure_model_loaded()

    def _ensure_model_loaded(self):
        if not os.path.exists(self.model_path):
            print("Model artifact not found. Training baseline model...")
            train_and_benchmark_models(save_dir=self.model_dir)

        self.model = joblib.load(self.model_path)

    def predict_one(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """
        Takes a feature dictionary and returns predicted CIPI and priority tier.
        """
        # Ensure all required features are present
        row = []
        for col in FEATURE_COLUMNS:
            val = features.get(col, 0.0)
            row.append(float(val))

        X = pd.DataFrame([row], columns=FEATURE_COLUMNS)
        pred = float(self.model.predict(X)[0])
        bounded_pred = round(min(100.0, max(0.0, pred)), 1)

        # Priority tier
        tier = "LOW"
        tier_meta = PRIORITY_TIERS["LOW"]
        for t_name in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
            if bounded_pred >= PRIORITY_TIERS[t_name]["min"]:
                tier = t_name
                tier_meta = PRIORITY_TIERS[t_name]
                break

        return {
            "predicted_cipi": bounded_pred,
            "priority_tier": tier,
            "badge_color": tier_meta["color"],
            "sla_hours": tier_meta["sla_hours"],
            "feature_dataframe": X
        }
