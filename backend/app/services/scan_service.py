import hashlib
from pathlib import Path
import struct
from typing import Any
import uuid
from bson import ObjectId
from fastapi import HTTPException, UploadFile, status
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import settings
from app.db import collections as cols
from app.schemas.scan import PCBScanRead
from app.services.ai_service import get_ai_service

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

EXTENSION_TO_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}

EWASTE_IMAGE_CATEGORIES = (
    "Desktop computers",
    "Laptops",
    "Motherboards",
    "RAM",
    "Processors",
    "Circuit boards",
    "Mobile phones",
    "Chargers",
    "Power supplies",
    "Other electronic waste",
)


def _detect_image_format_and_dimensions(content: bytes) -> tuple[str, int | None, int | None]:
    """Validate image magic bytes (JPG/JPEG, PNG, WEBP) and extract dimensions safely."""
    if content.startswith(b"\x89PNG\r\n\x1a\n") and len(content) >= 24:
        width, height = struct.unpack(">II", content[16:24])
        return "image/png", int(width), int(height)

    if content.startswith(b"\xff\xd8\xff"):
        width, height = _parse_jpeg_dimensions(content)
        return "image/jpeg", width, height

    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        width, height = _parse_webp_dimensions(content)
        return "image/webp", width, height

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Invalid or corrupted image content. Only valid JPG, JPEG, PNG, and WEBP images are allowed.",
    )


def _parse_jpeg_dimensions(content: bytes) -> tuple[int | None, int | None]:
    idx = 2
    length = len(content)
    while idx + 4 < length:
        if content[idx] != 0xFF:
            idx += 1
            continue
        marker = content[idx + 1]
        if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
            if idx + 9 <= length:
                height, width = struct.unpack(">HH", content[idx + 5 : idx + 9])
                return int(width), int(height)
            break
        if marker in {0xD8, 0xD9, 0x01} or (0xD0 <= marker <= 0xD7):
            idx += 2
            continue
        seg_len = struct.unpack(">H", content[idx + 2 : idx + 4])[0]
        if seg_len < 2:
            break
        idx += 2 + seg_len
    return None, None


def _parse_webp_dimensions(content: bytes) -> tuple[int | None, int | None]:
    if len(content) >= 30 and content[12:16] == b"VP8X":
        width = 1 + int.from_bytes(content[24:27], "little")
        height = 1 + int.from_bytes(content[27:30], "little")
        return width, height
    if len(content) >= 30 and content[12:16] == b"VP8 " and content[23:26] == b"\x9d\x01\x2a":
        width, height = struct.unpack("<HH", content[26:30])
        return width & 0x3FFF, height & 0x3FFF
    if len(content) >= 25 and content[12:16] == b"VP8L":
        b1, b2, b3, b4 = content[21:25]
        bits = b1 | (b2 << 8) | (b3 << 16) | (b4 << 24)
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    return None, None


def _normalize_category(board_type: str | None) -> str:
    if not board_type or not board_type.strip():
        return "Other electronic waste"
    cleaned = board_type.strip()
    if cleaned in EWASTE_IMAGE_CATEGORIES:
        return cleaned
    return cleaned[:100]


def serialize_upload_doc(doc: dict[str, Any]) -> PCBScanRead:
    data = cols.serialize_doc(doc) or {}
    return PCBScanRead.model_validate(data)


async def save_pcb_scan(
    db: AsyncDatabase,
    owner: dict[str, Any],
    file: UploadFile,
    board_name: str | None,
    board_type: str | None,
) -> dict[str, Any]:
    original_name = Path(file.filename or "upload.jpg").name
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{suffix}'. Allowed formats: JPG, JPEG, PNG, WEBP.",
        )

    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB size limit.",
        )

    detected_mime, width, height = _detect_image_format_and_dimensions(content)
    expected_mime = EXTENSION_TO_MIME[suffix]
    if detected_mime != expected_mime:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File extension '{suffix}' does not match actual image encoding ({detected_mime}).",
        )

    owner_oid: ObjectId = owner["_id"]
    user_upload_dir = settings.UPLOAD_DIR / str(owner_oid)
    user_upload_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4().hex}{suffix}"
    destination = (user_upload_dir / stored_filename).resolve()

    if settings.UPLOAD_DIR.resolve() not in destination.parents:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid upload path.")

    destination.write_bytes(content)
    checksum = hashlib.sha256(content).hexdigest()
    now = cols.utc_now()
    clean_board_name = (board_name or Path(original_name).stem or "E-Waste Upload").strip()[:160]
    clean_board_type = _normalize_category(board_type)

    image_id = ObjectId()
    analysis_id = ObjectId()

    upload_doc = {
        "_id": image_id,
        "owner_id": owner_oid,
        "analysis_id": analysis_id,
        "board_name": clean_board_name,
        "board_type": clean_board_type,
        "image_filename": original_name[:255],
        "image_path": str(destination),
        "mime_type": detected_mime,
        "file_size_bytes": len(content),
        "sha256_checksum": checksum,
        "image_width": width,
        "image_height": height,
        "status": "UPLOADED",
        "model_mode": None,
        "analysis_message": "Image validated and stored securely on the server. Ready for AI analysis.",
        "annotated_image_path": None,
        "created_at": now,
        "updated_at": now,
    }
    await db[cols.UPLOADED_IMAGES].insert_one(upload_doc)

    # Create paired analysis record linked via ObjectId reference `image_id`
    await db[cols.ANALYSES].insert_one(
        {
            "_id": analysis_id,
            "image_id": image_id,
            "owner_id": owner_oid,
            "device_name": clean_board_name,
            "board_type": clean_board_type,
            "image_filename": original_name[:255],
            "image_width": width,
            "image_height": height,
            "status": "UPLOADED",
            "ai_available": False,
            "model_mode": None,
            "analysis_message": upload_doc["analysis_message"],
            "annotated_image_path": None,
            "detected_count": 0,
            "confidence_summary": {"count": 0, "mean_confidence": 0.0, "min_confidence": 0.0, "max_confidence": 0.0},
            "recovery_summary": {},
            "created_at": now,
            "updated_at": now,
        }
    )

    return upload_doc


async def save_pcb_scan_batch(
    db: AsyncDatabase,
    owner: dict[str, Any],
    files: list[UploadFile],
    board_type: str | None,
) -> list[dict[str, Any]]:
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide at least one image file.",
        )
    if len(files) > 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 10 images allowed per batch upload.",
        )

    saved: list[dict[str, Any]] = []
    for item in files:
        doc = await save_pcb_scan(
            db=db,
            owner=owner,
            file=item,
            board_name=Path(item.filename or "E-Waste Upload").stem,
            board_type=board_type,
        )
        saved.append(doc)
    return saved


async def list_owned_scans(
    db: AsyncDatabase,
    owner_id: ObjectId,
    *,
    limit: int = 25,
    offset: int = 0,
    category: str | None = None,
    status_filter: str | None = None,
) -> list[dict[str, Any]]:
    query: dict[str, Any] = {"owner_id": owner_id}
    if category and category.strip():
        query["board_type"] = category.strip()
    if status_filter and status_filter.strip():
        query["status"] = status_filter.strip().upper()

    cursor = (
        db[cols.UPLOADED_IMAGES]
        .find(query)
        .sort("created_at", DESCENDING)
        .skip(max(0, offset))
        .limit(min(max(1, limit), 100))
    )
    return await cursor.to_list(length=min(max(1, limit), 100))


async def get_owned_scan(db: AsyncDatabase, scan_or_analysis_id: str, owner_id: ObjectId) -> dict[str, Any]:
    oid = cols.parse_object_id(scan_or_analysis_id, field_name="scan_id")
    scan = await db[cols.UPLOADED_IMAGES].find_one(
        {"$or": [{"_id": oid}, {"analysis_id": oid}], "owner_id": owner_id}
    )
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Uploaded scan record not found.")
    return scan


async def get_owned_analysis(db: AsyncDatabase, analysis_or_image_id: str, owner_id: ObjectId) -> dict[str, Any]:
    oid = cols.parse_object_id(analysis_or_image_id, field_name="analysis_id")
    doc = await db[cols.ANALYSES].find_one(
        {"$or": [{"_id": oid}, {"image_id": oid}], "owner_id": owner_id}
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found.")
    return doc


async def delete_owned_scan(db: AsyncDatabase, scan_id: str, owner_id: ObjectId) -> None:
    scan = await get_owned_scan(db=db, scan_or_analysis_id=scan_id, owner_id=owner_id)
    image_oid = scan["_id"]
    analysis_oid = scan.get("analysis_id")

    image_file = Path(scan["image_path"])
    annotated_file = Path(scan["annotated_image_path"]) if scan.get("annotated_image_path") else None

    await db[cols.UPLOADED_IMAGES].delete_one({"_id": image_oid, "owner_id": owner_id})
    if analysis_oid:
        await db[cols.ANALYSES].delete_one({"_id": analysis_oid, "owner_id": owner_id})
        await db[cols.DETECTED_COMPONENTS].delete_many({"analysis_id": analysis_oid, "owner_id": owner_id})
        await db[cols.REUSABILITY_PREDICTIONS].delete_many({"analysis_id": analysis_oid, "owner_id": owner_id})

    if image_file.exists() and image_file.is_file():
        image_file.unlink(missing_ok=True)
    if annotated_file and annotated_file.exists() and annotated_file.is_file():
        annotated_file.unlink(missing_ok=True)


def resolve_scan_image_path(scan: dict[str, Any]) -> Path:
    file_path = Path(scan["image_path"]).resolve()
    upload_root = settings.UPLOAD_DIR.resolve()
    if upload_root not in file_path.parents or not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored image file not found.")
    return file_path


def resolve_annotated_image_path(scan: dict[str, Any]) -> Path:
    ann_path = scan.get("annotated_image_path")
    if not ann_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Annotated image has not been generated for this scan.",
        )
    file_path = Path(ann_path).resolve()
    upload_root = settings.UPLOAD_DIR.resolve()
    if upload_root not in file_path.parents or not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Annotated image file not found.")
    return file_path


async def run_scan_analysis(db: AsyncDatabase, scan: dict[str, Any]) -> dict[str, Any]:
    ai_service = get_ai_service()
    image_oid: ObjectId = scan["_id"]
    owner_oid: ObjectId = scan["owner_id"]
    analysis_oid: ObjectId = scan.get("analysis_id") or image_oid

    annotated_dest = Path(scan["image_path"]).with_name(f"annotated_{str(image_oid)}.png")
    now = cols.utc_now()
    processing_message = "PCB component detection is processing."
    await db[cols.UPLOADED_IMAGES].update_one(
        {"_id": image_oid},
        {"$set": {"status": "PROCESSING", "analysis_message": processing_message, "updated_at": now}},
    )
    await db[cols.ANALYSES].update_one(
        {"_id": analysis_oid},
        {
            "$set": {
                "image_id": image_oid,
                "owner_id": owner_oid,
                "device_name": scan["board_name"],
                "board_type": scan["board_type"],
                "image_filename": scan["image_filename"],
                "status": "PROCESSING",
                "analysis_message": processing_message,
                "updated_at": now,
            },
            "$setOnInsert": {"created_at": now},
        },
        upsert=True,
    )

    # Directory for storing cropped component images used by condition assessment.
    component_crops_dir = Path(scan["image_path"]).parent / "component_crops" / str(image_oid)

    try:
        result = ai_service.analyze_pcb_image(
            image_path=scan["image_path"],
            board_type=scan["board_type"],
            annotated_output_path=str(annotated_dest),
            component_crops_dir=str(component_crops_dir),
        )
    except Exception as exc:
        err_msg = f"AI pipeline failed during execution: {exc}"
        await db[cols.UPLOADED_IMAGES].update_one(
            {"_id": image_oid},
            {"$set": {"status": "FAILED", "analysis_message": err_msg, "updated_at": now}},
        )
        await db[cols.ANALYSES].update_one(
            {"_id": analysis_oid},
            {"$set": {"status": "FAILED", "analysis_message": err_msg, "updated_at": now}},
        )
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=err_msg) from exc

    img_w = result.get("image_width") or scan.get("image_width")
    img_h = result.get("image_height") or scan.get("image_height")

    # Clear prior detections & predictions for clean re-run
    await db[cols.DETECTED_COMPONENTS].delete_many({"analysis_id": analysis_oid, "owner_id": owner_oid})
    await db[cols.REUSABILITY_PREDICTIONS].delete_many({"analysis_id": analysis_oid, "owner_id": owner_oid})

    ai_available = bool(result.get("ai_available", False))
    if not ai_available:
        reason = result.get("unavailable_reason") or "Model training or weight configuration is pending."
        model_mode = result.get("model_mode", "model_unavailable")
        if scan.get("annotated_image_path"):
            Path(scan["annotated_image_path"]).unlink(missing_ok=True)

        await db[cols.UPLOADED_IMAGES].update_one(
            {"_id": image_oid},
            {
                "$set": {
                    "image_width": img_w,
                    "image_height": img_h,
                    "status": "MODEL_UNAVAILABLE",
                    "model_mode": model_mode,
                    "analysis_message": reason,
                    "annotated_image_path": None,
                    "updated_at": now,
                }
            },
        )
        await db[cols.ANALYSES].update_one(
            {"_id": analysis_oid},
            {
                "$set": {
                    "image_id": image_oid,
                    "owner_id": owner_oid,
                    "device_name": scan["board_name"],
                    "board_type": scan["board_type"],
                    "image_filename": scan["image_filename"],
                    "image_width": img_w,
                    "image_height": img_h,
                    "status": "MODEL_UNAVAILABLE",
                    "ai_available": False,
                    "model_mode": model_mode,
                    "analysis_message": reason,
                    "annotated_image_path": None,
                    "detected_count": 0,
                    "confidence_summary": result.get(
                        "confidence_summary",
                        {"count": 0, "mean_confidence": 0.0, "min_confidence": 0.0, "max_confidence": 0.0},
                    ),
                    "recovery_summary": result.get("recovery_summary", {}),
                    "updated_at": now,
                },
                "$setOnInsert": {"created_at": now},
            },
            upsert=True,
        )
        await db[cols.NOTIFICATIONS].insert_one(
            {
                "user_id": owner_oid,
                "title": f"AI Model Pending: {scan['board_name']}",
                "message": reason,
                "category": "SYSTEM",
                "is_read": False,
                "created_at": now,
            }
        )
        await db[cols.RECOVERY_HISTORY].insert_one(
            {
                "owner_id": owner_oid,
                "analysis_id": analysis_oid,
                "image_id": image_oid,
                "action_type": "ANALYSIS",
                "title": f"Analysis Attempted (Model Pending): {scan['board_name']}",
                "device_name": scan["board_name"],
                "category": scan["board_type"],
                "status": "MODEL_UNAVAILABLE",
                "summary_metrics": {"detected_count": 0, "estimated_value_usd": 0.0},
                "created_at": now,
            }
        )
        return {
            "scan_id": str(image_oid),
            "analysis_id": str(analysis_oid),
            "status": "MODEL_UNAVAILABLE",
            "ai_available": False,
            "model_mode": model_mode,
            "model_name": result.get("model_name"),
            "model_class_names": result.get("model_class_names", []),
            "message": reason,
            "detected_count": 0,
            "total_component_count": 0,
            "component_names": [],
            "component_counts": {},
            "bounding_boxes": [],
            "confidence_scores": [],
            "confidence_summary": result.get(
                "confidence_summary",
                {"count": 0, "mean_confidence": 0.0, "min_confidence": 0.0, "max_confidence": 0.0},
            ),
            "has_annotated_image": False,
            "components": [],
            "recovery_summary": result.get("recovery_summary", {}),
        }

    # AI weights active -> persist detected components & reusability predictions
    model_mode = result.get("model_mode", "weights")
    analysis_msg = (
        "PCB component detection completed. Visual detection does not verify electrical "
        "functionality or reusability."
    )
    annotated_path = result.get("annotated_image_path")

    persisted_components: list[dict[str, Any]] = []
    for item in result.get("components", []):
        comp_oid = ObjectId()
        await db[cols.DETECTED_COMPONENTS].insert_one(
            {
                "_id": comp_oid,
                "analysis_id": analysis_oid,
                "image_id": image_oid,
                "owner_id": owner_oid,
                "label": item["label"],
                "category": item["category"],
                "class_id": item.get("class_id"),
                "model_class": item.get("model_class") or item["category"],
                "model_class_id": item.get("model_class_id"),
                "canonical_category": item.get("canonical_category"),
                "canonical_class_id": item.get("canonical_class_id"),
                "confidence": item["confidence"],
                "bbox": item["bbox"],
                "surface_condition": item["surface_condition"],
                "defect_probability": item["defect_probability"],
                # --- Component Condition Assessment (Phase 4) ---
                "visual_condition": item.get("visual_condition"),
                "visual_feature_indicators": item.get("visual_feature_indicators"),
                "assessment_reasoning": item.get("assessment_reasoning"),
                "assessment_method": item.get("assessment_method"),
                "image_quality_limitations": item.get("image_quality_limitations"),
                "assessment_limitations": item.get("assessment_limitations"),
                "visual_feature_values": item.get("visual_feature_values"),
                "created_at": now,
            }
        )
        await db[cols.REUSABILITY_PREDICTIONS].insert_one(
            {
                "component_id": comp_oid,
                "analysis_id": analysis_oid,
                "owner_id": owner_oid,
                "component_name": item["label"],
                "component_category": item["category"],
                "reusability_score": item["reusability_score"],
                "reusability_category": item["disposition"],
                "disposition": item["disposition"],
                "confidence_score": round(float(item["confidence"]), 4),
                "estimated_value_usd": item["estimated_value_usd"],
                "model_version": model_mode,
                "is_trained_model": bool(item.get("reusability_is_trained", False)),
                "shap_values": item.get("shap_values") or [],
                "lime_explanation": item.get("lime_explanation") or [],
                "rationale": item.get("rationale"),
                "created_at": now,
            }
        )
        persisted_components.append(
            {
                "component_id": str(comp_oid),
                "label": item["label"],
                "category": item["category"],
                "class_id": item.get("class_id"),
                "model_class": item.get("model_class") or item["category"],
                "model_class_id": item.get("model_class_id"),
                "canonical_category": item.get("canonical_category"),
                "canonical_class_id": item.get("canonical_class_id"),
                "confidence": item["confidence"],
                "bbox": item["bbox"],
                "reusability_score": item["reusability_score"],
                "reusability_is_trained": bool(item.get("reusability_is_trained", False)),
                "disposition": item["disposition"],
                "estimated_value_usd": item["estimated_value_usd"],
                # --- Component Condition Assessment (Phase 4) ---
                "visual_condition": item.get("visual_condition"),
                "visual_feature_indicators": item.get("visual_feature_indicators"),
                "assessment_reasoning": item.get("assessment_reasoning"),
                "assessment_method": item.get("assessment_method"),
                "image_quality_limitations": item.get("image_quality_limitations"),
                "assessment_limitations": item.get("assessment_limitations"),
                "visual_feature_values": item.get("visual_feature_values"),
            }
        )

    recovery_summary = result.get("recovery_summary", {})
    confs = [c["confidence"] for c in persisted_components]
    conf_summary = result.get("confidence_summary") or {
        "count": len(confs),
        "mean_confidence": round(sum(confs) / len(confs), 4) if confs else 0.0,
        "min_confidence": round(min(confs), 4) if confs else 0.0,
        "max_confidence": round(max(confs), 4) if confs else 0.0,
    }
    component_counts: dict[str, int] = {}
    for component in persisted_components:
        component_name = component.get("canonical_category") or component["model_class"]
        component_counts[component_name] = component_counts.get(component_name, 0) + 1

    await db[cols.UPLOADED_IMAGES].update_one(
        {"_id": image_oid},
        {
            "$set": {
                "image_width": img_w,
                "image_height": img_h,
                "status": "ANALYZED",
                "model_mode": model_mode,
                "model_name": result.get("model_name"),
                "analysis_message": analysis_msg,
                "annotated_image_path": annotated_path,
                "updated_at": now,
            }
        },
    )
    await db[cols.ANALYSES].update_one(
        {"_id": analysis_oid},
        {
            "$set": {
                "image_id": image_oid,
                "owner_id": owner_oid,
                "device_name": scan["board_name"],
                "board_type": scan["board_type"],
                "image_filename": scan["image_filename"],
                "image_width": img_w,
                "image_height": img_h,
                "status": "ANALYZED",
                "ai_available": True,
                "model_mode": model_mode,
                "model_name": result.get("model_name"),
                "model_class_names": result.get("model_class_names", []),
                "analysis_message": analysis_msg,
                "annotated_image_path": annotated_path,
                "detected_count": len(persisted_components),
                "component_counts": component_counts,
                "confidence_summary": conf_summary,
                "recovery_summary": recovery_summary,
                "updated_at": now,
            },
            "$setOnInsert": {"created_at": now},
        },
        upsert=True,
    )
    await db[cols.CUSTOMER_PROFILES].update_one(
        {"user_id": owner_oid},
        {"$inc": {"total_analyses": 1}, "$set": {"updated_at": now}},
    )
    await db[cols.NOTIFICATIONS].insert_one(
        {
            "user_id": owner_oid,
            "title": f"Analysis Complete: {scan['board_name']}",
            "message": (
                f"Identified {len(persisted_components)} component(s) with projected recovery value "
                f"${recovery_summary.get('total_estimated_value_usd', 0.0):.2f}."
            ),
            "category": "ANALYSIS",
            "is_read": False,
            "created_at": now,
        }
    )
    await db[cols.RECOVERY_HISTORY].insert_one(
        {
            "owner_id": owner_oid,
            "analysis_id": analysis_oid,
            "image_id": image_oid,
            "action_type": "ANALYSIS",
            "title": f"PCB Analysis Complete: {scan['board_name']}",
            "device_name": scan["board_name"],
            "category": scan["board_type"],
            "status": "ANALYZED",
            "summary_metrics": {
                "detected_count": len(persisted_components),
                "estimated_value_usd": recovery_summary.get("total_estimated_value_usd", 0.0),
            },
            "created_at": now,
        }
    )

    return {
        "scan_id": str(image_oid),
        "analysis_id": str(analysis_oid),
        "status": "ANALYZED",
        "ai_available": True,
        "model_mode": model_mode,
        "model_name": result.get("model_name"),
        "model_class_names": result.get("model_class_names", []),
        "message": analysis_msg,
        "detected_count": len(persisted_components),
        "total_component_count": len(persisted_components),
        "component_names": [c["category"] for c in persisted_components],
        "component_counts": component_counts,
        "bounding_boxes": [c["bbox"] for c in persisted_components],
        "confidence_scores": confs,
        "confidence_summary": conf_summary,
        "has_annotated_image": bool(annotated_path),
        "components": persisted_components,
        "recovery_summary": recovery_summary,
    }
