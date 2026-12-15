"""Centralized MongoDB collection registry, ObjectId utilities, and document serializers."""

from datetime import datetime, timezone
from typing import Any
from bson import ObjectId
from fastapi import HTTPException, status

# Primary Domain Collections (12 Core Collections)
USERS = "users"
CUSTOMER_PROFILES = "customer_profiles"
UPLOADED_IMAGES = "uploaded_images"
ANALYSES = "analyses"
DETECTED_COMPONENTS = "detected_components"
CONDITION_ASSESSMENTS = "condition_assessments"
REUSABILITY_PREDICTIONS = "reusability_predictions"
RECOVERY_ESTIMATIONS = "recovery_estimations"
AI_RECOMMENDATIONS = "ai_recommendations"
RECYCLERS = "recyclers"
RECOVERY_HISTORY = "recovery_history"
NOTIFICATIONS = "notifications"

# Operational & Reference Collections
COLLECTION_REQUESTS = "collection_requests"
DELIVERY_REQUESTS = "delivery_requests"
PRICE_REFERENCES = "price_references"
ADMIN_CATEGORIES = "admin_categories"
PASSWORD_RESET_TOKENS = "password_reset_tokens"
VERIFICATION_TOKENS = "verification_tokens"
REVOKED_TOKENS = "revoked_tokens"

ALL_COLLECTIONS: tuple[str, ...] = (
    USERS,
    CUSTOMER_PROFILES,
    UPLOADED_IMAGES,
    ANALYSES,
    DETECTED_COMPONENTS,
    CONDITION_ASSESSMENTS,
    REUSABILITY_PREDICTIONS,
    RECOVERY_ESTIMATIONS,
    AI_RECOMMENDATIONS,
    RECYCLERS,
    RECOVERY_HISTORY,
    NOTIFICATIONS,
    COLLECTION_REQUESTS,
    DELIVERY_REQUESTS,
    PRICE_REFERENCES,
    ADMIN_CATEGORIES,
    PASSWORD_RESET_TOKENS,
    VERIFICATION_TOKENS,
    REVOKED_TOKENS,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime | None) -> datetime:
    if dt is None:
        return utc_now()
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def parse_object_id(value: str | ObjectId, field_name: str = "id") -> ObjectId:
    """Validate and convert a string or ObjectId into a BSON ObjectId."""
    if isinstance(value, ObjectId):
        return value
    if not isinstance(value, str) or not ObjectId.is_valid(value.strip()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid MongoDB ObjectId for '{field_name}'.",
        )
    return ObjectId(value.strip())


def oid_str(value: ObjectId | str | None) -> str | None:
    if value is None:
        return None
    return str(value)


def _serialize_value(value: Any) -> Any:
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, list):
        return [_serialize_value(item) for item in value]
    if isinstance(value, dict):
        return serialize_doc(value)
    return value


def serialize_doc(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    """Convert a raw PyMongo document so `_id` becomes `id` and all ObjectIds serialize to strings."""
    if doc is None:
        return None
    out: dict[str, Any] = {}
    for key, value in doc.items():
        if key == "_id":
            out["id"] = str(value)
        else:
            out[key] = _serialize_value(value)
    return out
