from datetime import datetime
import re
from typing import Any, Literal
from pydantic import BaseModel, EmailStr, Field

UserRole = Literal["customer", "collecting_agent", "recycler", "administrator"]
VerificationStatus = Literal["PENDING_VERIFICATION", "VERIFIED", "REJECTED"]


def validate_mobile_digits(value: str) -> str:
    cleaned = value.strip()
    digits = re.sub(r"\D", "", cleaned)
    if len(digits) < 8 or len(digits) > 15:
        raise ValueError("Mobile number must contain between 8 and 15 digits.")
    if not re.fullmatch(r"\+?[0-9\s\-()]{8,22}", cleaned):
        raise ValueError("Mobile number contains invalid characters.")
    return cleaned


def validate_password_strength(value: str) -> str:
    if len(value) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
        raise ValueError("Password must include at least one letter and one number.")
    return value


class CollectingAgentProfileRead(BaseModel):
    address: str
    service_area: str
    id_document_filename: str
    verification_notes: str | None = None
    verified_at: datetime | None = None


class RecyclerProfileRead(BaseModel):
    organization_name: str
    contact_person: str
    address: str
    service_location: str = ""
    accepted_categories: list[str]
    accepted_component_categories: list[str] = Field(default_factory=list)
    recycling_services: list[str] = Field(default_factory=list)
    business_documents: list[dict[str, Any]]
    verification_notes: str | None = None
    verified_at: datetime | None = None


class UserBase(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    mobile_number: str = Field(min_length=8, max_length=30)
    role: UserRole = "customer"


class UserRead(UserBase):
    id: str
    is_active: bool
    is_email_verified: bool
    verification_status: VerificationStatus
    created_at: datetime
    agent_profile: CollectingAgentProfileRead | None = None
    recycler_profile: RecyclerProfileRead | None = None
