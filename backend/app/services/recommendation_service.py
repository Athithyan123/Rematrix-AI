from typing import Any
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from ai_engine.recommendations import RECOVERY_CATEGORIES
from app.db import collections as cols
from app.schemas.recommendation import RecoveryRecommendationRead, RecommendationRequest
from app.services.ai_service import get_ai_service


async def generate_recovery_recommendation(
    db: AsyncDatabase,
    *,
    owner_id: ObjectId,
    payload: RecommendationRequest,
) -> RecoveryRecommendationRead:
    """Predict Reuse/Repair/Refurbishment/Recycling and explain with SHAP & LIME in MongoDB."""
    analysis_oid = cols.parse_object_id(payload.analysis_id, "analysis_id") if payload.analysis_id else None
    comp_oid = cols.parse_object_id(payload.component_id, "component_id") if payload.component_id else None

    if analysis_oid is not None:
        analysis_doc = await db[cols.ANALYSES].find_one(
            {"$or": [{"_id": analysis_oid}, {"image_id": analysis_oid}], "owner_id": owner_id}
        )
        if not analysis_doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found.")
        analysis_oid = analysis_doc["_id"]

    if comp_oid is not None:
        comp_doc = await db[cols.DETECTED_COMPONENTS].find_one({"_id": comp_oid, "owner_id": owner_id})
        if not comp_doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Detected component not found.")
        if analysis_oid is None:
            analysis_oid = comp_doc.get("analysis_id")

    result = get_ai_service().recommend_recovery_pathway(
        preferred_algorithm=payload.preferred_algorithm,
        component_name=payload.component_name.strip(),
        component_category=payload.component_category.strip(),
        physical_condition=payload.physical_condition,
        functional_test_status=payload.functional_test_status,
        reusability_assessment=payload.reusability_assessment,
        estimated_recovery_value_usd=payload.estimated_recovery_value_usd,
        reuse_value_usd=payload.reuse_value_usd,
        repair_value_usd=payload.repair_value_usd,
        material_recovery_value_usd=payload.material_recovery_value_usd,
        damage_indicator_count=payload.damage_indicator_count,
        severe_damage_present=payload.severe_damage_present,
    )

    now = cols.utc_now()
    rec_oid = ObjectId()
    doc: dict[str, Any] = {
        "_id": rec_oid,
        "owner_id": owner_id,
        "analysis_id": analysis_oid,
        "component_id": comp_oid,
        "component_name": result["component_name"],
        "component_category": result["component_category"],
        "physical_condition": payload.physical_condition,
        "functional_test_status": payload.functional_test_status,
        "reusability_assessment": payload.reusability_assessment,
        "estimated_recovery_value_usd": payload.estimated_recovery_value_usd,
        "damage_indicator_count": payload.damage_indicator_count,
        "severe_damage_present": payload.severe_damage_present,
        "recommended_pathway": result["recommended_pathway"],
        "confidence_score": result["confidence_score"],
        "class_probabilities": result["class_probabilities"],
        "shap_feature_importance": result["shap_feature_importance"],
        "lime_local_explanation": result["lime_local_explanation"],
        "important_decision_factors": result["important_decision_factors"],
        "explanation_summary": result["explanation_summary"],
        "recommended_next_action": result["recommended_next_action"],
        "is_trained_model": result["is_trained_model"],
        "active_algorithm": result["active_algorithm"],
        "model_status": result["model_status"],
        "shap_method": result["shap_method"],
        "lime_method": result["lime_method"],
        "transparency_notice": result["transparency_notice"],
        "created_at": now,
    }

    if payload.persist:
        await db[cols.AI_RECOMMENDATIONS].insert_one(doc)
        await db[cols.RECOVERY_HISTORY].insert_one(
            {
                "owner_id": owner_id,
                "analysis_id": analysis_oid,
                "image_id": None,
                "action_type": "RECOMMENDATION",
                "title": f"Pathway Recommended: {doc['component_name']} -> {doc['recommended_pathway']}",
                "device_name": doc["component_name"],
                "category": doc["component_category"],
                "status": doc["recommended_pathway"],
                "summary_metrics": {
                    "confidence_score": doc["confidence_score"],
                    "estimated_recovery_value_usd": doc["estimated_recovery_value_usd"],
                },
                "created_at": now,
            }
        )

    return RecoveryRecommendationRead.model_validate(cols.serialize_doc(doc))


async def list_user_recommendations(
    db: AsyncDatabase,
    *,
    owner_id: ObjectId,
    analysis_id: str | None = None,
) -> list[RecoveryRecommendationRead]:
    query: dict[str, Any] = {"owner_id": owner_id}
    if analysis_id:
        oid = cols.parse_object_id(analysis_id, "analysis_id")
        query["analysis_id"] = oid
    rows = await (
        db[cols.AI_RECOMMENDATIONS].find(query).sort("created_at", DESCENDING).to_list(length=500)
    )
    return [RecoveryRecommendationRead.model_validate(cols.serialize_doc(r)) for r in rows]


def summarize_pathway_distribution(items: list[RecoveryRecommendationRead]) -> dict[str, int]:
    counts = {category: 0 for category in RECOVERY_CATEGORIES}
    for item in items:
        counts[item.recommended_pathway] = counts.get(item.recommended_pathway, 0) + 1
    return counts


async def get_owned_recommendation(
    db: AsyncDatabase,
    *,
    recommendation_or_analysis_id: str,
    owner_id: ObjectId,
) -> RecoveryRecommendationRead:
    oid = cols.parse_object_id(recommendation_or_analysis_id, field_name="recommendation_id")
    record = await db[cols.AI_RECOMMENDATIONS].find_one(
        {"$or": [{"_id": oid}, {"analysis_id": oid}], "owner_id": owner_id},
        sort=[("created_at", DESCENDING)],
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recovery recommendation not found.",
        )
    return RecoveryRecommendationRead.model_validate(cols.serialize_doc(record))


async def delete_owned_recommendation(
    db: AsyncDatabase,
    *,
    recommendation_id: str,
    owner_id: ObjectId,
) -> None:
    oid = cols.parse_object_id(recommendation_id, field_name="recommendation_id")
    result = await db[cols.AI_RECOMMENDATIONS].delete_one({"_id": oid, "owner_id": owner_id})
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recovery recommendation not found.",
        )
