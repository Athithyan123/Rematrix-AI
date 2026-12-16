"""Typed MongoDB document blueprints documenting the 12 core ReMatriX AI collections."""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class UserDocument(BaseModel):
    """Document stored in MongoDB `users` collection."""

    email: str
    full_name: str
    mobile_number: str
    hashed_password: str
    role: str = "customer"  # customer | collecting_agent | recycler | administrator
    is_active: bool = True
    is_email_verified: bool = False
    verification_status: str = "VERIFIED"  # PENDING_VERIFICATION | VERIFIED | REJECTED
    token_version: int = 1
    agent_profile: dict[str, Any] | None = None
    recycler_profile: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime


class CustomerProfileDocument(BaseModel):
    """Document stored in MongoDB `customer_profiles` collection (1:1 via `user_id`)."""

    user_id: str
    full_name: str
    email: str
    mobile_number: str
    preferred_address: str | None = None
    total_analyses: int = 0
    total_collections: int = 0
    created_at: datetime
    updated_at: datetime


class UploadedImageDocument(BaseModel):
    """Document stored in MongoDB `uploaded_images` collection."""

    owner_id: str
    board_name: str
    board_type: str
    image_filename: str
    image_path: str
    mime_type: str
    file_size_bytes: int
    sha256_checksum: str
    image_width: int | None = None
    image_height: int | None = None
    status: str = "UPLOADED"
    created_at: datetime
    updated_at: datetime


class AnalysisDocument(BaseModel):
    """Document stored in MongoDB `analyses` collection (linked to `image_id` and `owner_id`)."""

    image_id: str
    owner_id: str
    device_name: str
    board_type: str
    status: str = "UPLOADED"  # UPLOADED | ANALYZED | MODEL_UNAVAILABLE | FAILED
    ai_available: bool = False
    model_mode: str | None = None
    analysis_message: str | None = None
    annotated_image_path: str | None = None
    detected_count: int = 0
    confidence_summary: dict[str, Any] = Field(default_factory=dict)
    recovery_summary: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class DetectedComponentDocument(BaseModel):
    """Document stored in MongoDB `detected_components` collection."""

    analysis_id: str
    image_id: str
    owner_id: str
    label: str
    category: str
    confidence: float
    bbox: dict[str, Any] = Field(default_factory=dict)
    surface_condition: str
    defect_probability: float
    # --- Component Condition Assessment (Phase 4) ---
    visual_condition: str | None = None
    visual_feature_indicators: dict[str, Any] | None = None
    assessment_reasoning: str | None = None
    assessment_method: str | None = None
    image_quality_limitations: list[str] | None = None
    assessment_limitations: list[str] | None = None
    visual_feature_values: dict[str, Any] | None = None
    created_at: datetime


class ReusabilityPredictionDocument(BaseModel):
    """Document stored in MongoDB `reusability_predictions` collection."""

    component_id: str
    analysis_id: str | None = None
    owner_id: str
    component_name: str
    component_category: str
    reusability_score: float
    reusability_category: str
    disposition: str
    confidence_score: float = 0.0
    estimated_value_usd: float = 0.0
    model_version: str
    is_trained_model: bool = False
    shap_values: list[dict[str, Any]] = Field(default_factory=list)
    lime_explanation: list[dict[str, Any]] = Field(default_factory=list)
    rationale: str | None = None
    created_at: datetime


class RecoveryHistoryDocument(BaseModel):
    """Unified timeline entry stored in MongoDB `recovery_history` collection."""

    owner_id: str
    analysis_id: str | None = None
    image_id: str | None = None
    action_type: str  # ANALYSIS | ASSESSMENT | REUSABILITY | VALUATION | RECOMMENDATION | COLLECTION
    title: str
    device_name: str | None = None
    category: str | None = None
    status: str = "RECORDED"
    summary_metrics: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
