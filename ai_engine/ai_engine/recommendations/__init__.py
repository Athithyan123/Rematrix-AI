"""Explainable AI recovery pathway recommendations subpackage."""

from ai_engine.recommendations.explainer import RecommendationExplainer
from ai_engine.recommendations.recommender import (
    CONDITION_INTEGRITY_MAP,
    FEATURE_DISPLAY_LABELS,
    RECOMMENDATION_FEATURE_NAMES,
    RECOVERY_CATEGORIES,
    REUSABILITY_INDEX_MAP,
    RecoveryRecommendationClassifier,
    build_recommendation_features,
    score_rule_based_prototype,
)
from ai_engine.recommendations.trainer import RecommendationModelTrainer

__all__ = [
    "CONDITION_INTEGRITY_MAP",
    "FEATURE_DISPLAY_LABELS",
    "RECOMMENDATION_FEATURE_NAMES",
    "RECOVERY_CATEGORIES",
    "REUSABILITY_INDEX_MAP",
    "RecommendationExplainer",
    "RecommendationModelTrainer",
    "RecoveryRecommendationClassifier",
    "build_recommendation_features",
    "score_rule_based_prototype",
]
