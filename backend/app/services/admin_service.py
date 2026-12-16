import asyncio
from datetime import datetime, timezone
import hashlib
import json
import math
import re
from typing import Any

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.config import settings
from app.db import collections as cols
from app.schemas.admin import (
    AdminCategoryCreate,
    AdminCategoryRead,
    AdminCategoryUpdate,
    AdminCollectionUpdate,
    AdminUserPage,
    AdminUserStatusUpdate,
)
from app.schemas.user import UserRead
from app.services.auth_service import serialize_user_for_read
from app.services.ai_service import get_ai_service

ADMIN_USER_ROLES = {"customer", "collecting_agent", "recycler", "administrator"}
ACTIVE_COLLECTION_STATUSES = ["PENDING", "ASSIGNED", "IN_TRANSIT"]


async def _aggregate_to_list(
    db: AsyncDatabase,
    collection_name: str,
    pipeline: list[dict[str, Any]],
    *,
    length: int,
) -> list[dict[str, Any]]:
    cursor = await db[collection_name].aggregate(pipeline)
    return await cursor.to_list(length=length)


def _month_start(months_ago: int = 11) -> datetime:
    now = datetime.now(timezone.utc)
    month_index = now.year * 12 + now.month - 1 - months_ago
    return datetime(month_index // 12, month_index % 12 + 1, 1, tzinfo=timezone.utc)


async def _latest_reusability_value(db: AsyncDatabase) -> float:
    rows = await _aggregate_to_list(
        db,
        cols.REUSABILITY_PREDICTIONS,
        [
            {"$sort": {"created_at": DESCENDING, "_id": DESCENDING}},
            {
                "$group": {
                    "_id": "$component_id",
                    "estimated_value_usd": {"$first": "$estimated_value_usd"},
                }
            },
            {
                "$group": {
                    "_id": None,
                    "total": {"$sum": {"$ifNull": ["$estimated_value_usd", 0]}},
                }
            },
        ],
        length=1,
    )
    return round(float(rows[0]["total"]), 2) if rows else 0.0


def _load_model_artifact_metadata(runtime: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    model_path = get_ai_service().model_path
    if not model_path.is_file():
        return None, "Active checkpoint is unavailable; no evaluation metrics are shown."

    metadata_path = model_path.with_name(f"{model_path.stem}.metadata.json")
    if not metadata_path.is_file():
        return None, "Model evaluation metadata is unavailable."

    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, f"Model evaluation metadata could not be read: {exc}"

    if not isinstance(metadata, dict) or metadata.get("checkpoint_file") != model_path.name:
        return None, "Model evaluation metadata does not match the configured checkpoint."

    try:
        checkpoint_hash = hashlib.sha256(model_path.read_bytes()).hexdigest()
    except OSError as exc:
        return None, f"Active checkpoint could not be read: {exc}"
    metadata_hash = metadata.get("checkpoint_sha256")
    if not isinstance(metadata_hash, str) or metadata_hash.lower() != checkpoint_hash:
        return None, "Model evaluation metadata checksum does not match the active checkpoint."

    class_names = metadata.get("class_names")
    if not isinstance(class_names, list) or not all(isinstance(name, str) for name in class_names):
        return None, "Model evaluation metadata contains invalid class names."

    runtime_names = runtime.get("model_class_names") or []
    if runtime_names and runtime_names != class_names:
        return None, "Model evaluation metadata class order does not match the loaded checkpoint."

    runtime["model_name"] = metadata.get("model_name") or model_path.name
    runtime["model_class_names"] = class_names
    runtime["target_classes"] = class_names
    runtime["class_count"] = len(class_names)
    return metadata, None


async def get_admin_analytics(db: AsyncDatabase) -> dict[str, list[dict[str, Any]]]:
    start = _month_start()
    month_key = {"$dateToString": {"format": "%Y-%m", "date": "$created_at", "timezone": "UTC"}}

    analyses_task = _aggregate_to_list(
        db,
        cols.ANALYSES,
        [
            {"$match": {"created_at": {"$gte": start}}},
            {"$group": {"_id": month_key, "analyses": {"$sum": 1}}},
            {"$sort": {"_id": 1}},
        ],
        length=12,
    )
    categories_task = _aggregate_to_list(
        db,
        cols.DETECTED_COMPONENTS,
        [
            {"$group": {"_id": "$category", "count": {"$sum": 1}}},
            {"$sort": {"count": -1, "_id": 1}},
            {"$limit": 25},
        ],
        length=25,
    )
    reusability_task = _aggregate_to_list(
        db,
        cols.REUSABILITY_PREDICTIONS,
        [
            {"$sort": {"created_at": DESCENDING, "_id": DESCENDING}},
            {"$group": {"_id": "$component_id", "disposition": {"$first": "$disposition"}}},
            {"$group": {"_id": "$disposition", "count": {"$sum": 1}}},
            {"$sort": {"count": -1, "_id": 1}},
        ],
        length=20,
    )
    collection_task = _aggregate_to_list(
        db,
        cols.COLLECTION_REQUESTS,
        [
            {"$match": {"created_at": {"$gte": start}}},
            {
                "$group": {
                    "_id": month_key,
                    "requests": {"$sum": 1},
                    "completed": {"$sum": {"$cond": [{"$eq": ["$status", "COMPLETED"]}, 1, 0]}},
                }
            },
            {"$sort": {"_id": 1}},
        ],
        length=12,
    )
    deliveries_task = _aggregate_to_list(
        db,
        cols.DELIVERY_REQUESTS,
        [
            {"$group": {"_id": "$status", "count": {"$sum": 1}}},
            {"$sort": {"count": -1, "_id": 1}},
        ],
        length=20,
    )
    recommendations_task = _aggregate_to_list(
        db,
        cols.AI_RECOMMENDATIONS,
        [
            {"$group": {"_id": "$recommended_pathway", "count": {"$sum": 1}}},
            {"$sort": {"count": -1, "_id": 1}},
        ],
        length=20,
    )

    analyses, categories, dispositions, collections, deliveries, recommendations = await asyncio.gather(
        analyses_task,
        categories_task,
        reusability_task,
        collection_task,
        deliveries_task,
        recommendations_task,
    )
    return {
        "monthly_analysis_trends": [
            {"month": row["_id"], "count": int(row["analyses"])} for row in analyses
        ],
        "component_category_distribution": [
            {"category": row.get("_id") or "Uncategorized", "count": int(row["count"])}
            for row in categories
        ],
        "reusability_distribution": [
            {"disposition": row.get("_id") or "UNKNOWN", "count": int(row["count"])}
            for row in dispositions
        ],
        "collection_activity": [
            {
                "month": row["_id"],
                "requests": int(row["requests"]),
                "completed": int(row["completed"]),
            }
            for row in collections
        ],
        "recycler_delivery_statistics": [
            {"status": row.get("_id") or "UNKNOWN", "count": int(row["count"])}
            for row in deliveries
        ],
        "recovery_recommendation_distribution": [
            {"pathway": row.get("_id") or "UNKNOWN", "count": int(row["count"])}
            for row in recommendations
        ],
    }


async def get_admin_overview(db: AsyncDatabase, *, admin_user: dict[str, Any]) -> dict[str, Any]:
    users, agents, recyclers, pickups, analyses, components, completed, recovery_value, analytics = (
        await asyncio.gather(
            db[cols.USERS].count_documents({}),
            db[cols.USERS].count_documents({"role": "collecting_agent"}),
            db[cols.USERS].count_documents({"role": "recycler"}),
            db[cols.COLLECTION_REQUESTS].count_documents({}),
            db[cols.ANALYSES].count_documents({}),
            db[cols.DETECTED_COMPONENTS].count_documents({}),
            db[cols.COLLECTION_REQUESTS].count_documents({"status": "COMPLETED"}),
            _latest_reusability_value(db),
            get_admin_analytics(db),
        )
    )
    return {
        "admin_email": admin_user["email"],
        "total_users": users,
        "total_collecting_agents": agents,
        "total_recyclers": recyclers,
        "total_pickup_requests": pickups,
        "total_analyses": analyses,
        "total_components_identified": components,
        "completed_collections": completed,
        "estimated_recovery_value_usd": recovery_value,
        "pending_verifications": await db[cols.USERS].count_documents(
            {
                "role": {"$in": ["collecting_agent", "recycler"]},
                "verification_status": "PENDING_VERIFICATION",
            }
        ),
        "active_deliveries": await db[cols.DELIVERY_REQUESTS].count_documents(
            {"status": {"$in": ACTIVE_COLLECTION_STATUSES + ["MATCHED", "ACCEPTED", "RECEIVED", "PROCESSING"]}}
        ),
        "analytics": analytics,
    }


async def list_admin_users(
    db: AsyncDatabase,
    *,
    role: str | None = None,
    is_active: bool | None = None,
    verification_status: str | None = None,
    search: str | None = None,
    page: int = 1,
    page_size: int = 25,
) -> AdminUserPage:
    query: dict[str, Any] = {}
    if role and role.strip():
        normalized_role = role.strip().lower()
        if normalized_role not in ADMIN_USER_ROLES:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Invalid user role filter.")
        query["role"] = normalized_role
    if is_active is not None:
        query["is_active"] = is_active
    if verification_status and verification_status.strip():
        query["verification_status"] = verification_status.strip().upper()
    if search and search.strip():
        pattern = re.escape(search.strip())
        query["$or"] = [
            {"full_name": {"$regex": pattern, "$options": "i"}},
            {"email": {"$regex": pattern, "$options": "i"}},
        ]

    limit = min(max(page_size, 1), 100)
    total = await db[cols.USERS].count_documents(query)
    users = await (
        db[cols.USERS]
        .find(query)
        .sort("created_at", DESCENDING)
        .skip((max(page, 1) - 1) * limit)
        .limit(limit)
        .to_list(length=limit)
    )
    return AdminUserPage(
        total=total,
        page=max(page, 1),
        page_size=limit,
        total_pages=max(1, math.ceil(total / limit)) if total else 1,
        items=[serialize_user_for_read(user) for user in users],
    )


async def update_admin_user_status(
    db: AsyncDatabase,
    *,
    admin_user: dict[str, Any],
    user_id: str,
    payload: AdminUserStatusUpdate,
) -> UserRead:
    user_oid = cols.parse_object_id(user_id, field_name="user_id")
    target = await db[cols.USERS].find_one({"_id": user_oid})
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account not found.")
    if user_oid == admin_user["_id"] and not payload.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Administrators cannot deactivate their own account.")
    if target.get("role") == "administrator" and not payload.is_active and target.get("is_active", True):
        active_admins = await db[cols.USERS].count_documents(
            {"role": "administrator", "is_active": True}
        )
        if active_admins <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The last active administrator account cannot be deactivated.",
            )

    updates: dict[str, Any] = {
        "$set": {"is_active": payload.is_active, "updated_at": cols.utc_now()}
    }
    if not payload.is_active and target.get("is_active", True):
        updates["$inc"] = {"token_version": 1}
    await db[cols.USERS].update_one({"_id": user_oid}, updates)
    updated = await db[cols.USERS].find_one({"_id": user_oid})
    return serialize_user_for_read(updated or target)


async def list_admin_collections(
    db: AsyncDatabase,
    *,
    status_filter: str | None = None,
    assigned_agent_id: str | None = None,
    search: str | None = None,
    limit: int = 300,
) -> list[dict[str, Any]]:
    query: dict[str, Any] = {}
    if status_filter and status_filter.strip():
        query["status"] = status_filter.strip().upper()
    if assigned_agent_id and assigned_agent_id.strip():
        query["assigned_agent_id"] = cols.parse_object_id(assigned_agent_id, "assigned_agent_id")
    if search and search.strip():
        pattern = re.escape(search.strip())
        query["$or"] = [
            {"device_name": {"$regex": pattern, "$options": "i"}},
            {"ewaste_category": {"$regex": pattern, "$options": "i"}},
            {"pickup_address": {"$regex": pattern, "$options": "i"}},
        ]

    rows = await (
        db[cols.COLLECTION_REQUESTS]
        .find(query)
        .sort("created_at", DESCENDING)
        .limit(min(max(limit, 1), 500))
        .to_list(length=min(max(limit, 1), 500))
    )
    customer_ids = list({row["customer_id"] for row in rows if row.get("customer_id")})
    customers = (
        await db[cols.USERS].find({"_id": {"$in": customer_ids}}, {"full_name": 1, "email": 1}).to_list(length=500)
        if customer_ids
        else []
    )
    customers_by_id = {customer["_id"]: customer for customer in customers}
    result: list[dict[str, Any]] = []
    for row in rows:
        serialized = cols.serialize_doc(row) or {}
        customer = customers_by_id.get(row.get("customer_id"), {})
        serialized["customer_name"] = customer.get("full_name", "Unknown customer")
        serialized["customer_email"] = customer.get("email", "Unavailable")
        result.append(serialized)
    return result


async def update_admin_collection(
    db: AsyncDatabase,
    *,
    admin_user: dict[str, Any],
    request_id: str,
    payload: AdminCollectionUpdate,
) -> dict[str, Any]:
    request_oid = cols.parse_object_id(request_id, field_name="request_id")
    record = await db[cols.COLLECTION_REQUESTS].find_one({"_id": request_oid})
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup request not found.")

    now = cols.utc_now()
    updates: dict[str, Any] = {"updated_at": now, "updated_by_id": admin_user["_id"]}
    unsets: dict[str, str] = {}
    if "assigned_agent_id" in payload.model_fields_set:
        if payload.assigned_agent_id:
            agent_oid = cols.parse_object_id(payload.assigned_agent_id, "assigned_agent_id")
            agent = await db[cols.USERS].find_one(
                {
                    "_id": agent_oid,
                    "role": "collecting_agent",
                    "is_active": True,
                    "verification_status": "VERIFIED",
                }
            )
            if not agent:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Pickups can only be assigned to active, verified collecting agents.",
                )
            updates["assigned_agent_id"] = agent_oid
            updates["assigned_agent_name"] = agent.get("full_name", "Collecting agent")
            updates["assigned_at"] = now
            if "status" not in payload.model_fields_set and record.get("status") == "PENDING":
                updates["status"] = "ASSIGNED"
        else:
            unsets.update(
                {
                    "assigned_agent_id": "",
                    "assigned_agent_name": "",
                    "assigned_at": "",
                }
            )
            if "status" not in payload.model_fields_set and record.get("status") == "ASSIGNED":
                updates["status"] = "PENDING"

    requested_status = payload.status
    effective_agent = (
        updates.get("assigned_agent_id")
        if "assigned_agent_id" in updates
        else None if "assigned_agent_id" in unsets
        else record.get("assigned_agent_id")
    )
    if requested_status:
        if requested_status in {"ASSIGNED", "IN_TRANSIT", "COMPLETED"} and not effective_agent:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"A verified agent must be assigned before setting status to {requested_status}.",
            )
        updates["status"] = requested_status
        if requested_status == "COMPLETED":
            updates["collected_at"] = now

    update_doc: dict[str, Any] = {"$set": updates}
    if unsets:
        update_doc["$unset"] = unsets
    await db[cols.COLLECTION_REQUESTS].update_one({"_id": request_oid}, update_doc)
    updated = await db[cols.COLLECTION_REQUESTS].find_one({"_id": request_oid})
    if not updated:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Pickup request update was not persisted.")
    return updated


async def get_admin_agent_activity(db: AsyncDatabase) -> list[dict[str, Any]]:
    users = await (
        db[cols.USERS]
        .find({"role": "collecting_agent"})
        .sort("created_at", DESCENDING)
        .to_list(length=500)
    )
    activity_rows = await _aggregate_to_list(
        db,
        cols.COLLECTION_REQUESTS,
        [
            {"$match": {"assigned_agent_id": {"$type": "objectId"}}},
            {
                "$group": {
                    "_id": "$assigned_agent_id",
                    "assigned_count": {"$sum": 1},
                    "active_count": {
                        "$sum": {"$cond": [{"$in": ["$status", ACTIVE_COLLECTION_STATUSES]}, 1, 0]}
                    },
                    "completed_count": {
                        "$sum": {"$cond": [{"$eq": ["$status", "COMPLETED"]}, 1, 0]}
                    },
                    "last_activity_at": {"$max": "$updated_at"},
                }
            },
        ],
        length=500,
    )
    activity_by_agent = {row["_id"]: row for row in activity_rows}
    return [
        {
            "id": str(user["_id"]),
            "full_name": user.get("full_name", "Collecting agent"),
            "email": user.get("email", ""),
            "is_active": bool(user.get("is_active", True)),
            "verification_status": user.get("verification_status", "PENDING_VERIFICATION"),
            "assigned_count": int(activity_by_agent.get(user["_id"], {}).get("assigned_count", 0)),
            "active_count": int(activity_by_agent.get(user["_id"], {}).get("active_count", 0)),
            "completed_count": int(activity_by_agent.get(user["_id"], {}).get("completed_count", 0)),
            "last_activity_at": activity_by_agent.get(user["_id"], {}).get("last_activity_at"),
        }
        for user in users
    ]


async def get_admin_categories(
    db: AsyncDatabase,
    *,
    category_type: str | None = None,
) -> list[AdminCategoryRead]:
    query: dict[str, Any] = {}
    if category_type:
        if category_type not in {"ewaste", "component"}:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Category type must be 'ewaste' or 'component'.",
            )
        query["category_type"] = category_type
    rows = await (
        db[cols.ADMIN_CATEGORIES]
        .find(query)
        .sort([("category_type", 1), ("name", 1)])
        .to_list(length=500)
    )
    return [
        AdminCategoryRead(
            id=str(row["_id"]),
            category_type=row["category_type"],
            name=row["name"],
            is_active=bool(row.get("is_active", True)),
        )
        for row in rows
    ]


async def create_admin_category(
    db: AsyncDatabase,
    *,
    payload: AdminCategoryCreate,
) -> AdminCategoryRead:
    name = payload.name.strip()
    if len(name) < 2:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Category name is too short.")
    now = cols.utc_now()
    record = {
        "category_type": payload.category_type,
        "name": name,
        "is_active": True,
        "created_at": now,
        "updated_at": now,
    }
    try:
        result = await db[cols.ADMIN_CATEGORIES].insert_one(record)
    except DuplicateKeyError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This category already exists.") from exc
    return AdminCategoryRead(id=str(result.inserted_id), **{key: record[key] for key in ("category_type", "name", "is_active")})


async def update_admin_category(
    db: AsyncDatabase,
    *,
    category_id: str,
    payload: AdminCategoryUpdate,
) -> AdminCategoryRead:
    category_oid = cols.parse_object_id(category_id, field_name="category_id")
    existing = await db[cols.ADMIN_CATEGORIES].find_one({"_id": category_oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")
    updates: dict[str, Any] = {"updated_at": cols.utc_now()}
    if payload.name is not None:
        name = payload.name.strip()
        if len(name) < 2:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Category name is too short.")
        updates["name"] = name
    if payload.is_active is not None:
        updates["is_active"] = payload.is_active
    try:
        await db[cols.ADMIN_CATEGORIES].update_one({"_id": category_oid}, {"$set": updates})
    except DuplicateKeyError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This category already exists.") from exc
    updated = await db[cols.ADMIN_CATEGORIES].find_one({"_id": category_oid})
    if not updated:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Category update was not persisted.")
    return AdminCategoryRead(
        id=str(updated["_id"]),
        category_type=updated["category_type"],
        name=updated["name"],
        is_active=bool(updated.get("is_active", True)),
    )


async def get_admin_ai_statistics(db: AsyncDatabase) -> dict[str, Any]:
    analysis_statuses, model_modes, confidence_summary = await asyncio.gather(
        _aggregate_to_list(
            db,
            cols.ANALYSES,
            [{"$group": {"_id": "$status", "count": {"$sum": 1}}}, {"$sort": {"count": -1}}],
            length=20,
        ),
        _aggregate_to_list(
            db,
            cols.ANALYSES,
            [
                {"$group": {"_id": "$model_mode", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}},
            ],
            length=20,
        ),
        _aggregate_to_list(
            db,
            cols.ANALYSES,
            [
                {"$match": {"confidence_summary.mean_confidence": {"$type": "number"}}},
                {
                    "$group": {
                        "_id": None,
                        "mean_confidence": {"$avg": "$confidence_summary.mean_confidence"},
                        "sample_count": {"$sum": 1},
                    }
                },
            ],
            length=1,
        ),
    )
    runtime = get_ai_service().get_status()
    model_metadata, metadata_warning = _load_model_artifact_metadata(runtime)
    evaluation_results = model_metadata.get("evaluation_results") if model_metadata else None
    evaluation_note = (
        model_metadata.get("evaluation_note")
        if model_metadata
        else metadata_warning
    ) or "No verified model-evaluation results are available; confidence is not accuracy."

    return {
        "runtime": runtime,
        "analysis_status_distribution": [
            {"status": row.get("_id") or "UNKNOWN", "count": int(row["count"])}
            for row in analysis_statuses
        ],
        "model_mode_distribution": [
            {"mode": row.get("_id") or "Not recorded", "count": int(row["count"])}
            for row in model_modes
        ],
        "observed_mean_detection_confidence": (
            round(float(confidence_summary[0]["mean_confidence"]), 4) if confidence_summary else None
        ),
        "confidence_sample_count": int(confidence_summary[0]["sample_count"]) if confidence_summary else 0,
        "evaluation_results": evaluation_results,
        "evaluation_note": evaluation_note,
    }


async def get_admin_system_settings(db: AsyncDatabase) -> dict[str, Any]:
    from app.db.mongodb import check_database_health

    database_connected, detail = await check_database_health()
    return {
        "application_name": settings.APP_NAME,
        "application_version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "debug": settings.DEBUG,
        "database": {
            "engine": "MongoDB",
            "connected": database_connected,
            "detail": detail,
            "database_name": db.name,
        },
        "ai_model_mode": settings.AI_MODEL_MODE,
        "max_upload_size_mb": settings.MAX_UPLOAD_SIZE_MB,
    }


async def get_agent_pickups(db: AsyncDatabase, *, agent_id: ObjectId) -> list[dict[str, Any]]:
    rows = await (
        db[cols.COLLECTION_REQUESTS]
        .find(
            {
                "assigned_agent_id": agent_id,
                "status": {"$in": ["ASSIGNED", "IN_TRANSIT"]},
            }
        )
        .sort("created_at", DESCENDING)
        .limit(200)
        .to_list(length=200)
    )
    return [cols.serialize_doc(row) or {} for row in rows]
