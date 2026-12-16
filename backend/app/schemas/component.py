from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class BoundingBoxSchema(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float


class ComponentRead(BaseModel):
    id: str
    scan_id: str
    analysis_id: str | None = None
    label: str
    category: str
    class_id: int | None = None
    model_class: str | None = None
    model_class_id: int | None = None
    canonical_category: str | None = None
    canonical_class_id: int | None = None
    confidence: float
    bbox: dict[str, Any]
    surface_condition: str
    defect_probability: float
    created_at: datetime


class ReusabilityAssessmentRead(BaseModel):
    id: str
    component_id: str
    reusability_score: float = Field(ge=0.0, le=100.0)
    disposition: str
    estimated_value_usd: float
    model_version: str
    shap_values: list[dict[str, Any]] | dict[str, Any] | None = None
    lime_explanation: list[dict[str, Any]] | dict[str, Any] | None = None
    rationale: str | None = None
    created_at: datetime


class ExplainabilityResponse(BaseModel):
    assessment_id: str
    method: str
    reusability_score: float
    disposition: str
    attributions: list[dict[str, Any]] | dict[str, Any]
    rationale: str | None = None
