from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class CustomerDashboardSummary(BaseModel):
    total_analyses: int
    total_components_identified: int
    reusable_components: int
    pending_pickup_requests: int
    completed_collections: int
    estimated_recovery_value_usd: float


class CustomerDashboardCharts(BaseModel):
    monthly_analysis_activity: list[dict[str, Any]]
    component_category_distribution: list[dict[str, Any]]
    reusability_distribution: list[dict[str, Any]]
    recovery_recommendation_distribution: list[dict[str, Any]]


class CustomerRecentAnalysisItem(BaseModel):
    analysis_id: str
    image_id: str | None = None
    short_id: str
    device_name: str
    board_type: str
    component_count: int
    reusability_status: str
    estimated_value_usd: float
    date: datetime
    status: str


class CollectionRequestCreate(BaseModel):
    device_name: str = Field(min_length=2, max_length=160)
    ewaste_category: str = Field(min_length=2, max_length=120)
    quantity: int = Field(default=1, ge=1, le=5000)
    estimated_weight_kg: float = Field(default=1.0, gt=0.0, le=10000.0)
    pickup_address: str = Field(min_length=5, max_length=500)
    preferred_pickup_date: str | None = Field(default=None, max_length=40)
    scan_id: str | None = None
    notes: str | None = Field(default=None, max_length=600)


class CollectionRequestRead(BaseModel):
    id: str
    customer_id: str
    scan_id: str | None = None
    device_name: str
    ewaste_category: str
    quantity: int
    estimated_weight_kg: float
    pickup_address: str
    preferred_pickup_date: str | None = None
    notes: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime


class NotificationRead(BaseModel):
    id: str
    title: str
    message: str
    category: str
    is_read: bool
    created_at: datetime


class CustomerProfileSnapshot(BaseModel):
    id: str
    full_name: str
    email: str
    mobile_number: str
    role: str
    verification_status: str
    is_email_verified: bool
    created_at: datetime


class CustomerDashboardResponse(BaseModel):
    summary: CustomerDashboardSummary
    charts: CustomerDashboardCharts
    recent_analyses: list[CustomerRecentAnalysisItem]
    recent_collection_requests: list[CollectionRequestRead]
    recent_notifications: list[NotificationRead]
    profile: CustomerProfileSnapshot


class CustomerComponentItem(BaseModel):
    id: str
    scan_id: str
    analysis_id: str | None = None
    device_name: str
    label: str
    category: str
    class_id: int | None = None
    model_class: str | None = None
    model_class_id: int | None = None
    canonical_category: str | None = None
    canonical_class_id: int | None = None
    confidence: float
    bbox: dict[str, Any] = Field(default_factory=dict)
    surface_condition: str
    defect_probability: float
    reusability_score: float
    disposition: str
    estimated_value_usd: float
    reusability_is_trained: bool = False
    shap_values: list[dict[str, Any]] | dict[str, Any] | None = None
    lime_explanation: list[dict[str, Any]] | dict[str, Any] | None = None
    rationale: str | None = None
    # --- Component Condition Assessment (Phase 4) ---
    visual_condition: str | None = None
    visual_feature_indicators: dict[str, Any] | None = None
    assessment_reasoning: str | None = None
    assessment_method: str | None = None
    image_quality_limitations: list[str] | None = None
    assessment_limitations: list[str] | None = None
    visual_feature_values: dict[str, Any] | None = None
    created_at: datetime


class CustomerAnalysisDetailResponse(BaseModel):
    analysis_id: str
    image_id: str | None = None
    device_name: str
    board_type: str
    image_filename: str
    image_width: int | None = None
    image_height: int | None = None
    status: str
    model_mode: str | None = None
    model_name: str | None = None
    model_class_names: list[str] = Field(default_factory=list)
    component_counts: dict[str, int] = Field(default_factory=dict)
    analysis_message: str | None = None
    has_annotated_image: bool = False
    total_component_count: int = 0
    confidence_summary: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    components: list[CustomerComponentItem]
    recovery_plan: dict[str, Any] | None = None


class VerifiedRecyclerDirectoryItem(BaseModel):
    id: str
    user_id: str | None = None
    organization_name: str
    contact_person: str
    email: str
    mobile_number: str
    address: str
    service_location: str = ""
    accepted_categories: list[str]
    accepted_component_categories: list[str] = Field(default_factory=list)
    recycling_services: list[str] = Field(default_factory=list)
    capabilities_summary: str | None = None
    business_document_count: int = 0
    is_active: bool = True
    is_demonstration_data: bool = False
    verification_status: str = "VERIFIED"
    verification_notes: str | None = None
    verified_at: datetime | None = None
