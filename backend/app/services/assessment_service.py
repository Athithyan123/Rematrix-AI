from collections import Counter
import json
from pathlib import Path
from typing import Any
import uuid
from bson import ObjectId
from fastapi import HTTPException, UploadFile, status
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import settings
from app.db import collections as cols
from app.schemas.condition_assessment import ConditionAssessmentRead
from app.services.ai_service import get_ai_service
from app.services.scan_service import (
    ALLOWED_IMAGE_EXTENSIONS,
    EXTENSION_TO_MIME,
    _detect_image_format_and_dimensions,
)


def serialize_assessment(doc: dict[str, Any]) -> ConditionAssessmentRead:
    data = cols.serialize_doc(doc) or {}
    return ConditionAssessmentRead.model_validate(data)


async def _store_component_image(owner_id: ObjectId, image: UploadFile) -> tuple[str, str]:
    original_name = Path(image.filename or "component.png").name
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported component image format '{suffix}'. Allowed: JPG, JPEG, PNG, WEBP.",
        )

    content = await image.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded component image is empty.")

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Image exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.",
        )

    detected_mime, _, _ = _detect_image_format_and_dimensions(content)
    if detected_mime != EXTENSION_TO_MIME[suffix]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Component image file extension does not match actual encoded image content.",
        )

    target_dir = settings.ASSESSMENT_DIR / str(owner_id)
    target_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{suffix}"
    destination = (target_dir / stored_name).resolve()
    if settings.ASSESSMENT_DIR.resolve() not in destination.parents:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid storage path.")

    destination.write_bytes(content)
    return original_name[:255], str(destination)


def parse_json_payload(raw: str | None, default: Any) -> Any:
    if not raw or not raw.strip():
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid JSON input: {exc}",
        ) from exc


async def create_condition_assessment(
    db: AsyncDatabase,
    *,
    owner: dict[str, Any],
    component_name: str,
    component_category: str,
    image: UploadFile | None,
    visible_damage_indicators: list[str],
    physical_inspection: dict,
    functional_test_info: dict,
    component_id: str | None = None,
) -> dict[str, Any]:
    owner_oid: ObjectId = owner["_id"]
    comp_oid: ObjectId | None = None
    if component_id:
        comp_oid = cols.parse_object_id(component_id, field_name="component_id")
        comp_doc = await db[cols.DETECTED_COMPONENTS].find_one({"_id": comp_oid, "owner_id": owner_oid})
        if not comp_doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Detected component not found.")

    image_filename: str | None = None
    image_path: str | None = None
    if image is not None and image.filename:
        image_filename, image_path = await _store_component_image(owner_oid, image)

    ai_service = get_ai_service()
    result = ai_service.assess_component_condition(
        component_name=component_name.strip(),
        component_category=component_category.strip(),
        image_path=image_path,
        damage_indicators=visible_damage_indicators,
        physical_inspection=physical_inspection,
        functional_test=functional_test_info,
    )

    now = cols.utc_now()
    doc_id = ObjectId()
    doc = {
        "_id": doc_id,
        "owner_id": owner_oid,
        "component_id": comp_oid,
        "component_detection_id": comp_oid,
        "component_name": result.component_name,
        "component_category": result.component_category,
        "image_filename": image_filename,
        "image_path": image_path,
        "visible_damage_indicators": visible_damage_indicators,
        "physical_inspection": physical_inspection,
        "functional_test_info": functional_test_info,
        "extracted_image_features": result.extracted_image_features,
        "visual_condition": result.visual_condition,
        "electrical_status": result.electrical_status,
        "reusability_category": result.reusability_category,
        "confidence_score": result.confidence_score,
        "model_status": result.model_status,
        "is_trained_model": result.is_trained_model,
        "explanation": result.explanation,
        "suggested_next_action": result.suggested_next_action,
        "created_at": now,
        "updated_at": now,
    }
    await db[cols.CONDITION_ASSESSMENTS].insert_one(doc)
    await db[cols.NOTIFICATIONS].insert_one(
        {
            "user_id": owner_oid,
            "title": f"Condition Assessed: {doc['component_name']}",
            "message": f"Outcome: {doc['reusability_category']} (Visual: {doc['visual_condition']}).",
            "category": "ANALYSIS",
            "is_read": False,
            "created_at": now,
        }
    )
    await db[cols.RECOVERY_HISTORY].insert_one(
        {
            "owner_id": owner_oid,
            "analysis_id": None,
            "image_id": None,
            "action_type": "ASSESSMENT",
            "title": f"Condition Assessed: {doc['component_name']}",
            "device_name": doc["component_name"],
            "category": doc["component_category"],
            "status": doc["reusability_category"],
            "summary_metrics": {
                "visual_condition": doc["visual_condition"],
                "electrical_status": doc["electrical_status"],
                "confidence_score": doc["confidence_score"],
            },
            "created_at": now,
        }
    )
    return doc


async def list_user_condition_assessments(
    db: AsyncDatabase,
    owner_id: ObjectId,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    cursor = db[cols.CONDITION_ASSESSMENTS].find({"owner_id": owner_id}).sort("created_at", DESCENDING)
    items = await cursor.to_list(length=500)
    counts = Counter(item["reusability_category"] for item in items)
    distribution = [{"category": k, "count": v} for k, v in counts.items()]
    return items, distribution


async def get_owned_assessment(
    db: AsyncDatabase,
    assessment_or_component_id: str,
    owner_id: ObjectId,
) -> dict[str, Any]:
    oid = cols.parse_object_id(assessment_or_component_id, field_name="assessment_id")
    item = await db[cols.CONDITION_ASSESSMENTS].find_one(
        {"$or": [{"_id": oid}, {"component_id": oid}], "owner_id": owner_id},
        sort=[("created_at", DESCENDING)],
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Condition assessment not found.")
    return item


def resolve_assessment_image_path(item: dict[str, Any]) -> Path:
    img_path = item.get("image_path")
    if not img_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No image stored for this assessment.")
    file_path = Path(img_path).resolve()
    root = settings.ASSESSMENT_DIR.resolve()
    if root not in file_path.parents or not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored assessment image not found.")
    return file_path


async def delete_owned_assessment(db: AsyncDatabase, assessment_id: str, owner_id: ObjectId) -> None:
    oid = cols.parse_object_id(assessment_id, field_name="assessment_id")
    item = await db[cols.CONDITION_ASSESSMENTS].find_one({"_id": oid, "owner_id": owner_id})
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Condition assessment not found.")

    img = Path(item["image_path"]) if item.get("image_path") else None
    await db[cols.CONDITION_ASSESSMENTS].delete_one({"_id": oid, "owner_id": owner_id})
    if img and img.exists() and img.is_file():
        img.unlink(missing_ok=True)
