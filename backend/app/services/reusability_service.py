from typing import Any
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from ai_engine.valuation.price_catalog import get_default_price_reference
from app.db import collections as cols
from app.schemas.reusability import ReusabilityPredictRequest, ReusabilityPredictionRead
from app.services.ai_service import get_ai_service


async def predict_component_reusability(
    db: AsyncDatabase,
    *,
    component_id: str,
    owner_id: ObjectId,
    payload: ReusabilityPredictRequest,
) -> ReusabilityPredictionRead:
    """Compute or update component reusability prediction with SHAP & LIME and store in MongoDB."""
    comp_oid = cols.parse_object_id(component_id, field_name="component_id")
    comp_doc = await db[cols.DETECTED_COMPONENTS].find_one({"_id": comp_oid, "owner_id": owner_id})
    if not comp_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Detected component not found.")

    ai_service = get_ai_service()
    pipeline = ai_service._pipeline  # reuse loaded ReusabilityScorer, SHAP, LIME cleanly

    det_conf = payload.detection_confidence if payload.detection_confidence is not None else float(comp_doc.get("confidence", 0.8))
    def_prob = payload.defect_probability if payload.defect_probability is not None else float(comp_doc.get("defect_probability", 0.15))

    features = {
        "detection_confidence": det_conf,
        "defect_probability": def_prob,
        "pin_integrity": payload.pin_integrity,
        "thermal_burn_index": payload.thermal_burn_index,
        "oxidation_ratio": payload.oxidation_ratio,
        "package_intactness": payload.package_intactness,
        "category_value_prior": payload.category_value_prior,
    }

    score, disposition, _ = pipeline.reusability_scorer.predict(features)
    shap_values = pipeline.shap_explainer.explain(features, model=pipeline.reusability_scorer.model)
    lime_rules = pipeline.lime_explainer.explain(features)

    # Estimate value grounded in documented reference catalog
    ref = get_default_price_reference(comp_doc["category"])
    est_val = round(float(ref["reuse_reference_unit_usd"]) * (score / 100.0), 2)

    is_trained = bool(getattr(pipeline.reusability_scorer, "model", None) is not None)
    model_version = "sklearn_reusability_rf" if is_trained else "linear_reusability_baseline"

    if disposition == "DIRECT_REUSE":
        reus_cat = "Potentially Reusable"
    elif disposition == "REFURBISH":
        reus_cat = "Potentially Repairable"
    else:
        reus_cat = "Suitable for Material Recovery"

    rationale = (
        f"Component '{comp_doc['label']}' ({comp_doc['category']}) scored {score:.1f}/100 "
        f"({disposition}) using {model_version}."
    )
    if payload.functional_test_passed is False:
        score = min(score, 35.0)
        disposition = "MATERIAL_RECYCLE"
        reus_cat = "Suitable for Material Recovery"
        rationale += " Functional bench test failed, preventing direct reuse."

    now = cols.utc_now()
    doc = {
        "_id": ObjectId(),
        "component_id": comp_oid,
        "analysis_id": comp_doc.get("analysis_id"),
        "owner_id": owner_id,
        "component_name": comp_doc["label"],
        "component_category": comp_doc["category"],
        "reusability_score": round(float(score), 2),
        "reusability_category": reus_cat,
        "disposition": disposition,
        "confidence_score": round(float(det_conf), 4),
        "estimated_value_usd": est_val,
        "model_version": model_version,
        "is_trained_model": is_trained,
        "shap_values": shap_values,
        "lime_explanation": lime_rules,
        "rationale": rationale,
        "created_at": now,
    }
    await db[cols.REUSABILITY_PREDICTIONS].insert_one(doc)
    await db[cols.RECOVERY_HISTORY].insert_one(
        {
            "owner_id": owner_id,
            "analysis_id": comp_doc.get("analysis_id"),
            "image_id": comp_doc.get("image_id"),
            "action_type": "REUSABILITY",
            "title": f"Reusability Predicted: {comp_doc['label']} ({disposition})",
            "device_name": comp_doc["label"],
            "category": comp_doc["category"],
            "status": disposition,
            "summary_metrics": {"reusability_score": doc["reusability_score"], "estimated_value_usd": est_val},
            "created_at": now,
        }
    )
    return ReusabilityPredictionRead.model_validate(cols.serialize_doc(doc))


async def get_component_reusability(
    db: AsyncDatabase,
    *,
    component_id: str,
    owner_id: ObjectId,
) -> ReusabilityPredictionRead:
    comp_oid = cols.parse_object_id(component_id, field_name="component_id")
    doc = await db[cols.REUSABILITY_PREDICTIONS].find_one(
        {"component_id": comp_oid, "owner_id": owner_id},
        sort=[("created_at", DESCENDING)],
    )
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reusability prediction not found for this component.",
        )
    return ReusabilityPredictionRead.model_validate(cols.serialize_doc(doc))
