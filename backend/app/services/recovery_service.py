from collections import defaultdict
from typing import Any
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.db import collections as cols
from app.schemas.recovery import RecoveryOptimizeRequest, RecoveryPlanRead
from app.services.ai_service import get_ai_service
from app.services.scan_service import get_owned_analysis


async def get_scan_recovery_plan(
    db: AsyncDatabase,
    scan_or_analysis_id: str,
    owner_id: ObjectId,
) -> RecoveryPlanRead:
    analysis = await get_owned_analysis(db, scan_or_analysis_id, owner_id=owner_id)
    rec = analysis.get("recovery_summary") or {}
    if not rec or rec.get("sequence") is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recovery plan has not been generated for this scan yet.",
        )
    return RecoveryPlanRead(
        id=str(analysis["_id"]),
        scan_id=str(analysis["image_id"]) if analysis.get("image_id") else None,
        analysis_id=str(analysis["_id"]),
        strategy=rec.get("strategy", "MAX_VALUE_PER_MINUTE"),
        total_estimated_value_usd=float(rec.get("total_estimated_value_usd", 0.0)),
        total_estimated_minutes=float(rec.get("total_estimated_minutes", 0.0)),
        sequence=list(rec.get("sequence", [])),
        created_at=analysis["updated_at"],
    )


async def regenerate_recovery_plan(
    db: AsyncDatabase,
    scan_or_analysis_id: str,
    owner_id: ObjectId,
    payload: RecoveryOptimizeRequest,
) -> RecoveryPlanRead:
    analysis = await get_owned_analysis(db, scan_or_analysis_id, owner_id=owner_id)
    a_oid: ObjectId = analysis["_id"]
    components = await db[cols.DETECTED_COMPONENTS].find({"analysis_id": a_oid, "owner_id": owner_id}).to_list(length=500)

    if not components:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Analyze the PCB scan first before generating a recovery plan.",
        )

    comp_ids = [c["_id"] for c in components]
    preds = await db[cols.REUSABILITY_PREDICTIONS].find({"component_id": {"$in": comp_ids}}).to_list(length=500)
    pred_map = {p["component_id"]: p for p in preds}

    component_inputs = [
        {
            "component_id": str(c["_id"]),
            "label": c["label"],
            "category": c["category"],
            "reusability_score": pred_map[c["_id"]]["reusability_score"] if c["_id"] in pred_map else 0.0,
            "disposition": pred_map[c["_id"]]["disposition"] if c["_id"] in pred_map else "MATERIAL_RECYCLE",
            "estimated_value_usd": pred_map[c["_id"]]["estimated_value_usd"] if c["_id"] in pred_map else 0.0,
        }
        for c in components
    ]

    optimized = get_ai_service().optimize_recovery(
        components=component_inputs,
        strategy=payload.strategy,
        max_minutes=payload.max_extraction_minutes,
        min_reusability_score=payload.min_reusability_score,
    )

    now = cols.utc_now()
    recovery_summary = {
        "strategy": optimized["strategy"],
        "total_estimated_value_usd": optimized["total_estimated_value_usd"],
        "total_estimated_minutes": optimized["total_estimated_minutes"],
        "sequence": optimized["sequence"],
    }
    await db[cols.ANALYSES].update_one(
        {"_id": a_oid},
        {"$set": {"recovery_summary": recovery_summary, "updated_at": now}},
    )

    return RecoveryPlanRead(
        id=str(a_oid),
        scan_id=str(analysis["image_id"]) if analysis.get("image_id") else None,
        analysis_id=str(a_oid),
        strategy=recovery_summary["strategy"],
        total_estimated_value_usd=recovery_summary["total_estimated_value_usd"],
        total_estimated_minutes=recovery_summary["total_estimated_minutes"],
        sequence=recovery_summary["sequence"],
        created_at=now,
    )


async def build_analytics_overview(db: AsyncDatabase, owner_id: ObjectId) -> dict[str, Any]:
    analyses = await (
        db[cols.ANALYSES].find({"owner_id": owner_id}).sort("created_at", DESCENDING).to_list(length=500)
    )
    if not analyses:
        return {
            "summary": {
                "total_scans": 0,
                "detected_components": 0,
                "avg_reusability_score": 0.0,
                "estimated_salvage_usd": 0.0,
            },
            "disposition_by_category": [],
            "value_trend": [],
            "recent_components": [],
        }

    components = await (
        db[cols.DETECTED_COMPONENTS]
        .find({"owner_id": owner_id})
        .sort("created_at", DESCENDING)
        .to_list(length=1000)
    )
    preds = await db[cols.REUSABILITY_PREDICTIONS].find({"owner_id": owner_id}).to_list(length=1000)
    pred_map = {p["component_id"]: p for p in preds}

    avg_score = round(sum(float(p["reusability_score"]) for p in preds) / len(preds), 2) if preds else 0.0
    total_salvage = round(sum(float(p["estimated_value_usd"]) for p in preds), 2)

    grouped: dict[str, dict[str, int]] = defaultdict(
        lambda: {"reusable": 0, "refurbish": 0, "recycle": 0}
    )
    for comp in components:
        pred = pred_map.get(comp["_id"])
        disp = pred["disposition"] if pred else "MATERIAL_RECYCLE"
        bucket = grouped[comp["category"]]
        if disp == "DIRECT_REUSE":
            bucket["reusable"] += 1
        elif disp == "REFURBISH":
            bucket["refurbish"] += 1
        else:
            bucket["recycle"] += 1

    disposition_by_category = [{"category": k, **v} for k, v in grouped.items()]

    value_trend = [
        {
            "batch": a["device_name"][:18],
            "salvageValue": float((a.get("recovery_summary") or {}).get("total_estimated_value_usd", 0.0)),
            "extractionMinutes": float((a.get("recovery_summary") or {}).get("total_estimated_minutes", 0.0)),
        }
        for a in reversed(analyses[:8])
    ]

    recent_components = []
    for c in components[:20]:
        pred = pred_map.get(c["_id"])
        recent_components.append(
            {
                "id": str(c["_id"]),
                "label": c["label"],
                "category": c["category"],
                "confidence": float(c["confidence"]),
                "reusability_score": float(pred["reusability_score"]) if pred else 0.0,
                "disposition": pred["disposition"] if pred else "MATERIAL_RECYCLE",
                "estimated_value_usd": float(pred["estimated_value_usd"]) if pred else 0.0,
                "assessed_at": c["created_at"].isoformat(),
            }
        )

    return {
        "summary": {
            "total_scans": len(analyses),
            "detected_components": len(components),
            "avg_reusability_score": avg_score,
            "estimated_salvage_usd": total_salvage,
        },
        "disposition_by_category": disposition_by_category,
        "value_trend": value_trend,
        "recent_components": recent_components,
    }
