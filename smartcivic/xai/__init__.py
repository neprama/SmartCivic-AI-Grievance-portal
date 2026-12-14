"""
Explainable AI (XAI) package for SmartCivic AI.
Provides SHAP local attributions and automated natural language justifications.
"""
from .explainer import CivicXAIExplainer
from .narrative import generate_civic_narrative

__all__ = ["CivicXAIExplainer", "generate_civic_narrative"]
