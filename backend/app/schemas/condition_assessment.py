from datetime import datetime
from typing import Any
from pydantic import BaseModel, computed_field


class ConditionAssessmentMetadataResponse(BaseModel):
    is_trained_model: bool
    model_status: str
    disclaimer: str
    component_categories: list[str]
    damage_indicators: list[dict[str, str]]
    reusability_categories: list[str]


class ConditionAssessmentRead(BaseModel):
    id: str
    owner_id: str
    component_id: str | None = None
    component_detection_id: str | None = None
    component_name: str
    component_category: str
    image_filename: str | None = None
    image_path: str | None = None
    visible_damage_indicators: list[str]
    physical_inspection: dict[str, Any]
    functional_test_info: dict[str, Any]
    extracted_image_features: dict[str, Any]
    visual_condition: str
    electrical_status: str
    reusability_category: str
    confidence_score: float
    model_status: str
    is_trained_model: bool
    explanation: str
    suggested_next_action: str
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def has_image(self) -> bool:
        return bool(self.image_path)


class AssessmentDistributionItem(BaseModel):
    category: str
    count: int


class ConditionAssessmentHistoryResponse(BaseModel):
    total_assessments: int
    distribution: list[AssessmentDistributionItem]
    items: list[ConditionAssessmentRead]
