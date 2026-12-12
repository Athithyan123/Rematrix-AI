from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field

from app.schemas.customer import VerifiedRecyclerDirectoryItem

RECYCLER_COMPONENT_CATEGORIES: tuple[str, ...] = (
    "RAM",
    "CPU",
    "Motherboard",
    "Capacitor",
    "Resistor",
    "Circuit board",
    "Power supply component",
    "Storage device",
    "Connector",
    "Electronic cable",
)

RECYCLER_EWASTE_CATEGORIES: tuple[str, ...] = (
    "Printed Circuit Boards (PCBs)",
    "ICs & Microprocessors",
    "Power Electronics & MOSFETs",
    "Capacitors & Passive Components",
    "Consumer & Enterprise Logic Boards",
    "SMPS & Industrial Power Units",
    "Precious Metal Recovery Scrap",
    "CPUs",
    "Motherboards",
    "RAM",
)

RECYCLING_SERVICES: tuple[str, ...] = (
    "Component Harvesting",
    "Refurbishment & Re-Testing",
    "PCB Precious Metal Recovery",
    "Automated Sorting & Shredding",
    "Certified Data Sanitization",
    "Hazardous Capacitor & Battery Handling",
)

MATERIAL_RECOVERY_REQUIREMENTS: tuple[str, ...] = (
    "Direct Component Reuse",
    "Refurbishment & Repair",
    "Precious Metal Recovery",
    "Hazardous Material Containment",
    "Bulk E-Waste Recycling",
)

DeliveryStatus = Literal[
    "PENDING",
    "MATCHED",
    "ACCEPTED",
    "IN_TRANSIT",
    "RECEIVED",
    "PROCESSING",
    "COMPLETED",
    "REJECTED",
    "CANCELLED",
]

DELIVERY_STATUSES: tuple[str, ...] = (
    "PENDING",
    "MATCHED",
    "ACCEPTED",
    "IN_TRANSIT",
    "RECEIVED",
    "PROCESSING",
    "COMPLETED",
    "REJECTED",
    "CANCELLED",
)


class RecyclerMetadataResponse(BaseModel):
    component_categories: list[str]
    ewaste_categories: list[str]
    recycling_services: list[str]
    recovery_requirements: list[str]
    delivery_statuses: list[str]
    production_data_notice: str


class RecyclerMatchRequest(BaseModel):
    analysis_id: str | None = None
    collection_request_id: str | None = None
    component_categories: list[str] = Field(default_factory=list)
    ewaste_categories: list[str] = Field(default_factory=list)
    service_location: str | None = Field(default=None, max_length=200)
    recovery_requirement: str | None = Field(default=None, max_length=120)
    required_services: list[str] = Field(default_factory=list)
    limit: int = Field(default=10, ge=1, le=50)


class RecyclerMatchResult(BaseModel):
    recycler: VerifiedRecyclerDirectoryItem
    match_score: float = Field(ge=0.0, le=100.0)
    match_tier: str
    score_breakdown: dict[str, float]
    matched_component_categories: list[str]
    matched_ewaste_categories: list[str]
    matched_services: list[str]
    location_match: bool
    match_reasons: list[str]


class RecyclerMatchResponse(BaseModel):
    query_summary: dict[str, Any]
    total_verified_evaluated: int
    total_matches: int
    matches: list[RecyclerMatchResult]


class DeliveryRequestCreate(BaseModel):
    recycler_id: str
    analysis_id: str | None = None
    collection_request_id: str | None = None
    batch_title: str = Field(min_length=2, max_length=180)
    ewaste_category: str = Field(min_length=2, max_length=140)
    component_categories: list[str] = Field(default_factory=list)
    recovery_requirement: str = Field(default="Direct Component Reuse", max_length=120)
    quantity: int = Field(default=1, ge=1, le=10000)
    estimated_weight_kg: float = Field(default=1.0, gt=0.0, le=50000.0)
    pickup_address: str = Field(min_length=4, max_length=500)
    service_location: str | None = Field(default=None, max_length=200)
    notes: str | None = Field(default=None, max_length=800)


class DeliveryStatusUpdate(BaseModel):
    status: DeliveryStatus
    status_notes: str | None = Field(default=None, max_length=600)
    recycler_id: str | None = None


class DeliveryRequestRead(BaseModel):
    id: str
    customer_id: str
    customer_name: str
    customer_email: str
    recycler_id: str
    recycler_user_id: str | None = None
    recycler_name: str
    recycler_service_location: str = ""
    analysis_id: str | None = None
    collection_request_id: str | None = None
    batch_title: str
    ewaste_category: str
    component_categories: list[str]
    recovery_requirement: str
    quantity: int
    estimated_weight_kg: float
    pickup_address: str
    service_location: str = ""
    match_score: float | None = None
    match_reasons: list[str] = Field(default_factory=list)
    status: str
    status_notes: str | None = None
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class AdminRecyclerUpdateRequest(BaseModel):
    organization_name: str | None = Field(default=None, min_length=2, max_length=180)
    contact_person: str | None = Field(default=None, min_length=2, max_length=120)
    mobile_number: str | None = Field(default=None, min_length=8, max_length=30)
    address: str | None = Field(default=None, min_length=5, max_length=400)
    service_location: str | None = Field(default=None, min_length=2, max_length=200)
    accepted_categories: list[str] | None = None
    accepted_component_categories: list[str] | None = None
    recycling_services: list[str] | None = None
    capabilities_summary: str | None = Field(default=None, max_length=500)
    is_active: bool | None = None
    verification_status: Literal["PENDING_VERIFICATION", "VERIFIED", "REJECTED"] | None = None
    verification_notes: str | None = Field(default=None, max_length=500)


class DemoSeedResponse(BaseModel):
    inserted_count: int
    existing_count: int
    is_demonstration_data: bool = True
    message: str
