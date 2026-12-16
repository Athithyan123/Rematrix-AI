from collections import Counter, defaultdict
from typing import Any
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.db import collections as cols
from app.schemas.customer import (
    CollectionRequestCreate,
    CollectionRequestRead,
    CustomerAnalysisDetailResponse,
    CustomerComponentItem,
    CustomerDashboardResponse,
    CustomerProfileSnapshot,
    CustomerRecentAnalysisItem,
    NotificationRead,
)
from app.services.recycler_service import get_recycler_detail, list_verified_recyclers

DISPOSITION_LABELS = {
    "DIRECT_REUSE": "Direct Reuse",
    "REFURBISH": "Refurbish & Test",
    "MATERIAL_RECYCLE": "Material Recycle",
}

RECOMMENDATION_LABELS = {
    "DIRECT_REUSE": "Direct Component Reuse",
    "REFURBISH": "Refurbish & Bench Validate",
    "MATERIAL_RECYCLE": "Certified Material Recycling",
}


def _summarize_scan_reusability(reusability_preds: list[dict[str, Any]]) -> str:
    if not reusability_preds:
        return "Pending Analysis"
    if any(not prediction.get("is_trained_model", False) for prediction in reusability_preds):
        return "Visual estimate only — electrical testing required"
    dispositions = [p.get("disposition") for p in reusability_preds if p.get("disposition")]
    if not dispositions:
        return "Pending Analysis"
    reusable_count = sum(1 for d in dispositions if d == "DIRECT_REUSE")
    refurb_count = sum(1 for d in dispositions if d == "REFURBISH")
    if reusable_count > 0:
        return f"{reusable_count} Reusable"
    if refurb_count > 0:
        return f"{refurb_count} Refurbishable"
    return "Material Recycle"


def _build_component_item(
    comp_doc: dict[str, Any],
    pred_doc: dict[str, Any] | None,
    device_name: str,
) -> CustomerComponentItem:
    return CustomerComponentItem(
        id=str(comp_doc["_id"]),
        scan_id=str(comp_doc.get("image_id") or comp_doc.get("analysis_id")),
        analysis_id=str(comp_doc.get("analysis_id")) if comp_doc.get("analysis_id") else None,
        device_name=device_name,
        label=comp_doc["label"],
        category=comp_doc["category"],
        class_id=comp_doc.get("class_id"),
        model_class=comp_doc.get("model_class"),
        model_class_id=comp_doc.get("model_class_id"),
        canonical_category=comp_doc.get("canonical_category"),
        canonical_class_id=comp_doc.get("canonical_class_id"),
        confidence=float(comp_doc["confidence"]),
        bbox=dict(comp_doc.get("bbox") or {}),
        surface_condition=comp_doc.get("surface_condition", "Unknown"),
        defect_probability=float(comp_doc.get("defect_probability", 0.0)),
        reusability_score=float(pred_doc["reusability_score"]) if pred_doc else 0.0,
        disposition=pred_doc.get("disposition", "MATERIAL_RECYCLE") if pred_doc else "MATERIAL_RECYCLE",
        estimated_value_usd=float(pred_doc["estimated_value_usd"]) if pred_doc else 0.0,
        reusability_is_trained=bool(pred_doc.get("is_trained_model", False)) if pred_doc else False,
        shap_values=pred_doc.get("shap_values") if pred_doc else None,
        lime_explanation=pred_doc.get("lime_explanation") if pred_doc else None,
        rationale=pred_doc.get("rationale") if pred_doc else None,
        # --- Component Condition Assessment (Phase 4) ---
        visual_condition=comp_doc.get("visual_condition"),
        visual_feature_indicators=comp_doc.get("visual_feature_indicators"),
        assessment_reasoning=comp_doc.get("assessment_reasoning"),
        assessment_method=comp_doc.get("assessment_method"),
        image_quality_limitations=comp_doc.get("image_quality_limitations"),
        assessment_limitations=comp_doc.get("assessment_limitations"),
        visual_feature_values=comp_doc.get("visual_feature_values"),
        created_at=comp_doc["created_at"],
    )


async def build_customer_dashboard(db: AsyncDatabase, customer: dict[str, Any]) -> CustomerDashboardResponse:
    customer_oid: ObjectId = customer["_id"]

    analyses = await (
        db[cols.ANALYSES].find({"owner_id": customer_oid}).sort("created_at", DESCENDING).to_list(length=500)
    )
    all_components = await (
        db[cols.DETECTED_COMPONENTS]
        .find({"owner_id": customer_oid})
        .sort("created_at", DESCENDING)
        .to_list(length=2000)
    )
    all_reus = await (
        db[cols.REUSABILITY_PREDICTIONS]
        .find({"owner_id": customer_oid})
        .sort("created_at", DESCENDING)
        .to_list(length=2000)
    )
    valuation_rows = await (
        db[cols.RECOVERY_ESTIMATIONS]
        .find({"owner_id": customer_oid})
        .to_list(length=1000)
    )
    collections = await (
        db[cols.COLLECTION_REQUESTS]
        .find({"customer_id": customer_oid})
        .sort("created_at", DESCENDING)
        .to_list(length=200)
    )
    notifications = await (
        db[cols.NOTIFICATIONS]
        .find({"user_id": customer_oid})
        .sort("created_at", DESCENDING)
        .limit(8)
        .to_list(length=8)
    )

    comps_by_analysis: dict[ObjectId, list[dict[str, Any]]] = defaultdict(list)
    for c in all_components:
        comps_by_analysis[c["analysis_id"]].append(c)

    preds_by_analysis: dict[ObjectId, list[dict[str, Any]]] = defaultdict(list)
    for p in all_reus:
        if p.get("analysis_id"):
            preds_by_analysis[p["analysis_id"]].append(p)

    monthly_buckets: dict[str, dict[str, int]] = defaultdict(lambda: {"analyses": 0, "components": 0})
    recent_analyses: list[CustomerRecentAnalysisItem] = []

    for analysis in analyses:
        a_oid = analysis["_id"]
        comps = comps_by_analysis.get(a_oid, [])
        preds = preds_by_analysis.get(a_oid, [])
        month_key = cols.ensure_utc(analysis["created_at"]).strftime("%Y-%m")
        monthly_buckets[month_key]["analyses"] += 1
        monthly_buckets[month_key]["components"] += len(comps)

        scan_value = round(sum(float(p.get("estimated_value_usd", 0.0)) for p in preds), 2)
        if len(recent_analyses) < 8:
            recent_analyses.append(
                CustomerRecentAnalysisItem(
                    analysis_id=str(a_oid),
                    image_id=str(analysis["image_id"]) if analysis.get("image_id") else None,
                    short_id=str(a_oid)[-8:].upper(),
                    device_name=analysis["device_name"],
                    board_type=analysis["board_type"],
                    component_count=len(comps),
                    reusability_status=_summarize_scan_reusability(preds),
                    estimated_value_usd=scan_value,
                    date=analysis["created_at"],
                    status=analysis["status"],
                )
            )

    trained_predictions = [p for p in all_reus if p.get("is_trained_model") is True]
    reusable_count = sum(1 for p in trained_predictions if p.get("disposition") == "DIRECT_REUSE")
    scan_recovery_total = sum(float(p.get("estimated_value_usd", 0.0)) for p in all_reus)
    standalone_val_total = sum(float(v.get("recommended_value_usd", 0.0)) for v in valuation_rows)
    estimated_recovery_total = round(scan_recovery_total + standalone_val_total, 2)

    pending_pickups = sum(
        1 for req in collections if req.get("status") in {"PENDING", "ASSIGNED", "IN_TRANSIT"}
    )
    completed_collections = sum(1 for req in collections if req.get("status") == "COMPLETED")

    monthly_activity = [
        {"month": month, **counts}
        for month, counts in sorted(monthly_buckets.items())
    ]

    category_counts = Counter(c["category"] for c in all_components)
    category_distribution = [
        {"category": cat, "count": count}
        for cat, count in category_counts.most_common()
    ]

    disposition_counts = Counter(
        p["disposition"] for p in trained_predictions if p.get("disposition")
    )
    reusability_distribution = [
        {
            "key": disp,
            "status": DISPOSITION_LABELS.get(disp, disp),
            "count": count,
        }
        for disp, count in disposition_counts.items()
    ]
    recommendation_distribution = [
        {
            "key": disp,
            "recommendation": RECOMMENDATION_LABELS.get(disp, disp),
            "count": count,
        }
        for disp, count in disposition_counts.items()
    ]

    safe_user = cols.serialize_doc(customer) or {}
    return CustomerDashboardResponse(
        summary={
            "total_analyses": len(analyses),
            "total_components_identified": len(all_components),
            "reusable_components": reusable_count,
            "pending_pickup_requests": pending_pickups,
            "completed_collections": completed_collections,
            "estimated_recovery_value_usd": estimated_recovery_total,
        },
        charts={
            "monthly_analysis_activity": monthly_activity,
            "component_category_distribution": category_distribution,
            "reusability_distribution": reusability_distribution,
            "recovery_recommendation_distribution": recommendation_distribution,
        },
        recent_analyses=recent_analyses,
        recent_collection_requests=[
            CollectionRequestRead.model_validate(cols.serialize_doc(r)) for r in collections[:5]
        ],
        recent_notifications=[
            NotificationRead.model_validate(cols.serialize_doc(n)) for n in notifications
        ],
        profile=CustomerProfileSnapshot.model_validate(safe_user),
    )


async def list_customer_analyses(db: AsyncDatabase, customer_id: ObjectId) -> list[CustomerRecentAnalysisItem]:
    analyses = await (
        db[cols.ANALYSES].find({"owner_id": customer_id}).sort("created_at", DESCENDING).to_list(length=500)
    )
    all_components = await db[cols.DETECTED_COMPONENTS].find({"owner_id": customer_id}).to_list(length=2000)
    all_preds = await db[cols.REUSABILITY_PREDICTIONS].find({"owner_id": customer_id}).to_list(length=2000)

    comps_by_a: dict[ObjectId, list[dict]] = defaultdict(list)
    for c in all_components:
        comps_by_a[c["analysis_id"]].append(c)

    preds_by_a: dict[ObjectId, list[dict]] = defaultdict(list)
    for p in all_preds:
        if p.get("analysis_id"):
            preds_by_a[p["analysis_id"]].append(p)

    items: list[CustomerRecentAnalysisItem] = []
    for a in analyses:
        a_oid = a["_id"]
        comps = comps_by_a.get(a_oid, [])
        preds = preds_by_a.get(a_oid, [])
        scan_val = round(sum(float(p.get("estimated_value_usd", 0.0)) for p in preds), 2)
        items.append(
            CustomerRecentAnalysisItem(
                analysis_id=str(a_oid),
                image_id=str(a["image_id"]) if a.get("image_id") else None,
                short_id=str(a_oid)[-8:].upper(),
                device_name=a["device_name"],
                board_type=a["board_type"],
                component_count=len(comps),
                reusability_status=_summarize_scan_reusability(preds),
                estimated_value_usd=scan_val,
                date=a["created_at"],
                status=a["status"],
            )
        )
    return items


async def get_customer_analysis_detail(
    db: AsyncDatabase,
    scan_or_analysis_id: str,
    customer_id: ObjectId,
) -> CustomerAnalysisDetailResponse:
    oid = cols.parse_object_id(scan_or_analysis_id, field_name="analysis_id")
    analysis = await db[cols.ANALYSES].find_one(
        {"$or": [{"_id": oid}, {"image_id": oid}], "owner_id": customer_id}
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found.")

    a_oid = analysis["_id"]
    comps = await (
        db[cols.DETECTED_COMPONENTS]
        .find({"analysis_id": a_oid, "owner_id": customer_id})
        .sort("created_at", DESCENDING)
        .to_list(length=500)
    )
    preds = await db[cols.REUSABILITY_PREDICTIONS].find({"analysis_id": a_oid}).to_list(length=500)
    pred_by_comp = {p["component_id"]: p for p in preds}

    items = [
        _build_component_item(c, pred_by_comp.get(c["_id"]), analysis["device_name"])
        for c in comps
    ]
    confs = [float(c.confidence) for c in items]
    conf_summary = analysis.get("confidence_summary") or {
        "count": len(confs),
        "mean_confidence": round(sum(confs) / len(confs), 4) if confs else 0.0,
        "min_confidence": round(min(confs), 4) if confs else 0.0,
        "max_confidence": round(max(confs), 4) if confs else 0.0,
    }
    rec_sum = analysis.get("recovery_summary")
    recovery_plan = None
    if rec_sum and rec_sum.get("sequence") is not None:
        recovery_plan = {
            "id": str(a_oid),
            "strategy": rec_sum.get("strategy", "MAX_VALUE_PER_MINUTE"),
            "total_estimated_value_usd": rec_sum.get("total_estimated_value_usd", 0.0),
            "total_estimated_minutes": rec_sum.get("total_estimated_minutes", 0.0),
            "sequence": rec_sum.get("sequence", []),
        }

    return CustomerAnalysisDetailResponse(
        analysis_id=str(a_oid),
        image_id=str(analysis["image_id"]) if analysis.get("image_id") else None,
        device_name=analysis["device_name"],
        board_type=analysis["board_type"],
        image_filename=analysis.get("image_filename", ""),
        image_width=analysis.get("image_width"),
        image_height=analysis.get("image_height"),
        status=analysis["status"],
        model_mode=analysis.get("model_mode"),
        model_name=analysis.get("model_name"),
        model_class_names=analysis.get("model_class_names", []),
        component_counts=analysis.get(
            "component_counts",
            {
                name: sum(
                    1 for component in items
                    if (component.canonical_category or component.model_class or component.category) == name
                )
                for name in sorted(
                    {
                        component.canonical_category or component.model_class or component.category
                        for component in items
                    }
                )
            },
        ),
        analysis_message=analysis.get("analysis_message"),
        has_annotated_image=bool(analysis.get("annotated_image_path")),
        total_component_count=len(items),
        confidence_summary=conf_summary,
        created_at=analysis["created_at"],
        components=items,
        recovery_plan=recovery_plan,
    )


async def list_customer_components(
    db: AsyncDatabase,
    customer_id: ObjectId,
    analysis_or_scan_id: str | None = None,
    limit: int = 100,
) -> list[CustomerComponentItem]:
    query: dict[str, Any] = {"owner_id": customer_id}
    if analysis_or_scan_id:
        oid = cols.parse_object_id(analysis_or_scan_id, field_name="analysis_id")
        query["$or"] = [{"analysis_id": oid}, {"image_id": oid}]

    comps = await (
        db[cols.DETECTED_COMPONENTS]
        .find(query)
        .sort("created_at", DESCENDING)
        .limit(min(max(1, limit), 200))
        .to_list(length=min(max(1, limit), 200))
    )
    if not comps:
        return []

    comp_ids = [c["_id"] for c in comps]
    analysis_ids = list({c["analysis_id"] for c in comps if c.get("analysis_id")})
    preds = await db[cols.REUSABILITY_PREDICTIONS].find({"component_id": {"$in": comp_ids}}).to_list(length=500)
    pred_map = {p["component_id"]: p for p in preds}

    analyses = await db[cols.ANALYSES].find({"_id": {"$in": analysis_ids}}).to_list(length=500)
    name_map = {a["_id"]: a.get("device_name", "PCB Scan") for a in analyses}

    return [
        _build_component_item(c, pred_map.get(c["_id"]), name_map.get(c["analysis_id"], "PCB Scan"))
        for c in comps
    ]


async def create_collection_request(
    db: AsyncDatabase,
    customer: dict[str, Any],
    payload: CollectionRequestCreate,
) -> dict[str, Any]:
    customer_oid: ObjectId = customer["_id"]
    scan_oid: ObjectId | None = None
    if payload.scan_id is not None:
        cand_oid = cols.parse_object_id(payload.scan_id, field_name="scan_id")
        owned_scan = await db[cols.ANALYSES].find_one(
            {"$or": [{"_id": cand_oid}, {"image_id": cand_oid}], "owner_id": customer_oid}
        )
        if not owned_scan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Referenced PCB analysis scan was not found for this account.",
            )
        scan_oid = owned_scan["_id"]

    now = cols.utc_now()
    doc = {
        "_id": ObjectId(),
        "customer_id": customer_oid,
        "scan_id": scan_oid,
        "device_name": payload.device_name.strip(),
        "ewaste_category": payload.ewaste_category.strip(),
        "quantity": payload.quantity,
        "estimated_weight_kg": payload.estimated_weight_kg,
        "pickup_address": payload.pickup_address.strip(),
        "preferred_pickup_date": payload.preferred_pickup_date,
        "notes": payload.notes.strip() if payload.notes else None,
        "status": "PENDING",
        "created_at": now,
        "updated_at": now,
    }
    await db[cols.COLLECTION_REQUESTS].insert_one(doc)
    await db[cols.CUSTOMER_PROFILES].update_one(
        {"user_id": customer_oid},
        {"$inc": {"total_collections": 1}, "$set": {"updated_at": now}},
    )
    await db[cols.NOTIFICATIONS].insert_one(
        {
            "user_id": customer_oid,
            "title": "Pickup Request Scheduled",
            "message": f"Collection request for '{doc['device_name']}' ({doc['quantity']} unit(s)) is pending agent assignment.",
            "category": "COLLECTION",
            "is_read": False,
            "created_at": now,
        }
    )
    await db[cols.RECOVERY_HISTORY].insert_one(
        {
            "owner_id": customer_oid,
            "analysis_id": scan_oid,
            "image_id": None,
            "action_type": "COLLECTION",
            "title": f"Pickup Requested: {doc['device_name']}",
            "device_name": doc["device_name"],
            "category": doc["ewaste_category"],
            "status": "PENDING",
            "summary_metrics": {"quantity": doc["quantity"], "estimated_weight_kg": doc["estimated_weight_kg"]},
            "created_at": now,
        }
    )
    return doc


async def list_customer_collections(db: AsyncDatabase, customer_id: ObjectId) -> list[dict[str, Any]]:
    return await (
        db[cols.COLLECTION_REQUESTS]
        .find({"customer_id": customer_id})
        .sort("created_at", DESCENDING)
        .to_list(length=200)
    )


async def cancel_collection_request(
    db: AsyncDatabase,
    request_id: str,
    customer_id: ObjectId,
) -> dict[str, Any]:
    req_oid = cols.parse_object_id(request_id, field_name="request_id")
    record = await db[cols.COLLECTION_REQUESTS].find_one({"_id": req_oid, "customer_id": customer_id})
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Collection request not found.")
    if record.get("status") == "COMPLETED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Completed collections cannot be cancelled.",
        )
    now = cols.utc_now()
    await db[cols.COLLECTION_REQUESTS].update_one(
        {"_id": req_oid, "customer_id": customer_id},
        {"$set": {"status": "CANCELLED", "updated_at": now}},
    )
    return await db[cols.COLLECTION_REQUESTS].find_one({"_id": req_oid}) or record


async def list_customer_notifications(db: AsyncDatabase, customer_id: ObjectId) -> list[dict[str, Any]]:
    return await (
        db[cols.NOTIFICATIONS]
        .find({"user_id": customer_id})
        .sort("created_at", DESCENDING)
        .to_list(length=100)
    )


async def mark_notification_read(
    db: AsyncDatabase,
    notification_id: str,
    customer_id: ObjectId,
) -> dict[str, Any]:
    notif_oid = cols.parse_object_id(notification_id, field_name="notification_id")
    item = await db[cols.NOTIFICATIONS].find_one({"_id": notif_oid, "user_id": customer_id})
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    await db[cols.NOTIFICATIONS].update_one({"_id": notif_oid}, {"$set": {"is_read": True}})
    return await db[cols.NOTIFICATIONS].find_one({"_id": notif_oid}) or item
