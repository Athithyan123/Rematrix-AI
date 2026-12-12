from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class ReusabilityPredictRequest(BaseModel):
    detection_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    defect_probability: float | None = Field(default=None, ge=0.0, le=1.0)
    pin_integrity: float = Field(default=0.82, ge=0.0, le=1.0)
    thermal_burn_index: float = Field(default=0.08, ge=0.0, le=1.0)
    oxidation_ratio: float = Field(default=0.05, ge=0.0, le=1.0)
    package_intactness: float = Field(default=0.88, ge=0.0, le=1.0)
    category_value_prior: float = Field(default=0.70, ge=0.0, le=1.0)
    functional_test_passed: bool | None = None


class ReusabilityPredictionRead(BaseModel):
    id: str
    component_id: str
    analysis_id: str | None = None
    owner_id: str
    component_name: str
    component_category: str
    reusability_score: float
    reusability_category: str
    disposition: str
    confidence_score: float
    estimated_value_usd: float
    model_version: str
    is_trained_model: bool
    shap_values: list[dict[str, Any]]
    lime_explanation: list[dict[str, Any]]
    rationale: str | None = None
    created_at: datetime
