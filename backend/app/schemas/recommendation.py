from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class RecommendationOption(BaseModel):
    id: str
    label: str


class RecommendationMetadataResponse(BaseModel):
    is_trained_model: bool
    active_algorithm: str
    model_status: str
    prototype_disclosure: str
    recovery_categories: list[str]
    available_algorithms: list[str]
    component_categories: list[str]
    physical_conditions: list[str]
    reusability_options: list[str]
    functional_test_statuses: list[RecommendationOption]


class RecommendationRequest(BaseModel):
    analysis_id: str | None = None
    component_id: str | None = None
    component_name: str = Field(..., min_length=2, max_length=160)
    component_category: str = Field(..., min_length=2, max_length=80)
    physical_condition: str = Field(default="Minor Wear / Fair", min_length=2, max_length=80)
    functional_test_status: str = Field(default="NOT_VERIFIED_PHOTO_ONLY", min_length=2, max_length=60)
    reusability_assessment: str = Field(default="Requires Inspection", min_length=2, max_length=80)
    estimated_recovery_value_usd: float = Field(default=0.0, ge=0.0, le=100000.0)
    reuse_value_usd: float | None = Field(default=None, ge=0.0, le=100000.0)
    repair_value_usd: float | None = Field(default=None, ge=0.0, le=100000.0)
    material_recovery_value_usd: float | None = Field(default=None, ge=0.0, le=100000.0)
    damage_indicator_count: int = Field(default=0, ge=0, le=20)
    severe_damage_present: bool = False
    preferred_algorithm: str = Field(default="auto", pattern="^(auto|random_forest|xgboost)$")
    persist: bool = True


class RecoveryRecommendationRead(BaseModel):
    id: str
    owner_id: str
    analysis_id: str | None = None
    component_id: str | None = None
    component_name: str
    component_category: str
    physical_condition: str
    functional_test_status: str
    reusability_assessment: str
    estimated_recovery_value_usd: float
    damage_indicator_count: int
    severe_damage_present: bool
    recommended_pathway: str
    confidence_score: float
    class_probabilities: dict[str, float]
    shap_feature_importance: list[dict[str, Any]]
    lime_local_explanation: list[dict[str, Any]]
    important_decision_factors: list[dict[str, Any]]
    explanation_summary: str
    recommended_next_action: str
    is_trained_model: bool
    active_algorithm: str
    model_status: str
    shap_method: str
    lime_method: str
    transparency_notice: str
    created_at: datetime


class RecommendationHistoryResponse(BaseModel):
    total_recommendations: int
    pathway_distribution: dict[str, int]
    items: list[RecoveryRecommendationRead]
