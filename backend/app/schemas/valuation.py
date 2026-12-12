from datetime import datetime
from pydantic import BaseModel, Field


class PriceReferenceRead(BaseModel):
    id: str
    component_category: str
    item_label: str
    reuse_reference_unit_usd: float
    repair_reference_unit_usd: float
    material_recovery_unit_usd: float
    typical_refurb_cost_usd: float
    currency: str
    price_source: str
    reference_date: str
    is_demonstration_data: bool
    notes: str
    created_at: datetime


class FunctionalOption(BaseModel):
    id: str
    label: str


class ValuationMetadataResponse(BaseModel):
    is_trained_regression_model: bool
    model_status: str
    non_guarantee_disclaimer: str
    demonstration_data_notice: str
    component_categories: list[str]
    physical_conditions: list[str]
    reusability_options: list[str]
    functional_verification_statuses: list[FunctionalOption]


class ValuationEstimateItemInput(BaseModel):
    component_id: str | None = None
    analysis_id: str | None = None
    component_name: str = Field(..., min_length=2, max_length=160)
    component_category: str = Field(..., min_length=2, max_length=80)
    quantity: int = Field(default=1, ge=1, le=10000)
    physical_condition: str = Field(default="Minor Wear / Fair", min_length=2, max_length=80)
    reusability_assessment: str = Field(default="Requires Inspection", min_length=2, max_length=80)
    functional_verification_status: str = Field(default="NOT_VERIFIED_PHOTO_ONLY", min_length=2, max_length=60)
    price_reference_id: str | None = None


class ValuationBatchRequest(BaseModel):
    items: list[ValuationEstimateItemInput] = Field(..., min_length=1, max_length=50)
    persist: bool = True


class RecoveryValueEstimateRead(BaseModel):
    id: str
    owner_id: str
    component_id: str | None = None
    analysis_id: str | None = None
    price_reference_id: str | None = None
    component_name: str
    component_category: str
    quantity: int
    physical_condition: str
    reusability_assessment: str
    functional_verification_status: str
    unit_reuse_value_usd: float
    unit_repair_value_usd: float
    unit_material_recovery_value_usd: float
    reuse_value_usd: float
    repair_value_usd: float
    material_recovery_value_usd: float
    recommended_pathway: str
    recommended_value_usd: float
    uncertainty_low_usd: float
    uncertainty_high_usd: float
    uncertainty_percent: float
    currency: str
    estimation_date: str
    price_source: str
    price_reference_date: str
    is_demonstration_data: bool
    is_trained_regression_model: bool
    model_status: str
    assumptions: list[str]
    explanation: str
    disclaimer: str
    created_at: datetime


class ValuationComparisonPoint(BaseModel):
    category: str
    amount_usd: float
    description: str


class ValuationBatchResponse(BaseModel):
    component_count: int
    total_quantity: int
    total_reuse_value_usd: float
    total_repair_value_usd: float
    total_material_recovery_value_usd: float
    total_estimated_value_usd: float
    uncertainty_low_usd: float
    uncertainty_high_usd: float
    currency: str
    estimation_date: str
    price_sources: list[str]
    price_reference_dates: list[str]
    is_demonstration_data: bool
    is_trained_regression_model: bool
    model_status: str
    comparison_breakdown: list[ValuationComparisonPoint]
    estimates: list[RecoveryValueEstimateRead]
    disclaimer: str


class ValuationHistoryResponse(BaseModel):
    total_estimates: int
    total_quantity: int
    cumulative_reuse_value_usd: float
    cumulative_repair_value_usd: float
    cumulative_material_recovery_value_usd: float
    cumulative_recommended_value_usd: float
    estimates: list[RecoveryValueEstimateRead]
