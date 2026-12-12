from datetime import datetime, timezone
from typing import Any
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import ASCENDING, DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from ai_engine.valuation.price_catalog import DEFAULT_PRICE_REFERENCES, get_default_price_reference
from app.db import collections as cols
from app.schemas.valuation import (
    PriceReferenceRead,
    RecoveryValueEstimateRead,
    ValuationBatchRequest,
    ValuationBatchResponse,
)
from app.services.ai_service import get_ai_service


async def ensure_price_references_seeded(db: AsyncDatabase) -> list[dict[str, Any]]:
    """Ensure documented demonstration reference prices exist in MongoDB."""
    existing = await (
        db[cols.PRICE_REFERENCES].find({}).sort("component_category", ASCENDING).to_list(length=100)
    )
    if existing:
        return existing

    now = cols.utc_now()
    docs = [
        {
            "component_category": entry.component_category,
            "item_label": entry.item_label,
            "reuse_reference_unit_usd": entry.reuse_reference_unit_usd,
            "repair_reference_unit_usd": entry.repair_reference_unit_usd,
            "material_recovery_unit_usd": entry.material_recovery_unit_usd,
            "typical_refurb_cost_usd": entry.typical_refurb_cost_usd,
            "currency": entry.currency,
            "price_source": entry.price_source,
            "reference_date": entry.reference_date,
            "is_demonstration_data": entry.is_demonstration_data,
            "notes": entry.notes,
            "created_at": now,
        }
        for entry in DEFAULT_PRICE_REFERENCES
    ]
    await db[cols.PRICE_REFERENCES].insert_many(docs)
    return await db[cols.PRICE_REFERENCES].find({}).sort("component_category", ASCENDING).to_list(length=100)


async def list_price_references(db: AsyncDatabase) -> list[PriceReferenceRead]:
    rows = await ensure_price_references_seeded(db)
    return [PriceReferenceRead.model_validate(cols.serialize_doc(r)) for r in rows]


async def _resolve_reference_for_item(
    db: AsyncDatabase,
    *,
    component_category: str,
    price_reference_id: str | None,
) -> tuple[ObjectId | None, dict[str, Any]]:
    seeded = await ensure_price_references_seeded(db)

    if price_reference_id is not None:
        ref_oid = cols.parse_object_id(price_reference_id, field_name="price_reference_id")
        explicit_ref = await db[cols.PRICE_REFERENCES].find_one({"_id": ref_oid})
        if explicit_ref is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Requested price reference record was not found.",
            )
        return explicit_ref["_id"], {
            "reuse_reference_unit_usd": explicit_ref["reuse_reference_unit_usd"],
            "repair_reference_unit_usd": explicit_ref["repair_reference_unit_usd"],
            "material_recovery_unit_usd": explicit_ref["material_recovery_unit_usd"],
            "typical_refurb_cost_usd": explicit_ref["typical_refurb_cost_usd"],
            "currency": explicit_ref["currency"],
            "price_source": explicit_ref["price_source"],
            "reference_date": explicit_ref["reference_date"],
            "is_demonstration_data": explicit_ref["is_demonstration_data"],
        }

    normalized = component_category.strip().lower()
    for row in seeded:
        if row["component_category"].strip().lower() == normalized:
            return row["_id"], {
                "reuse_reference_unit_usd": row["reuse_reference_unit_usd"],
                "repair_reference_unit_usd": row["repair_reference_unit_usd"],
                "material_recovery_unit_usd": row["material_recovery_unit_usd"],
                "typical_refurb_cost_usd": row["typical_refurb_cost_usd"],
                "currency": row["currency"],
                "price_source": row["price_source"],
                "reference_date": row["reference_date"],
                "is_demonstration_data": row["is_demonstration_data"],
            }

    return None, get_default_price_reference(component_category)


async def run_recovery_value_estimation(
    db: AsyncDatabase,
    *,
    owner_id: ObjectId,
    payload: ValuationBatchRequest,
) -> ValuationBatchResponse:
    """Estimate Reuse, Repair, and Material Recovery values and optionally persist in MongoDB."""
    resolved_ref_oids: list[ObjectId | None] = []
    engine_items: list[dict[str, Any]] = []
    item_meta_oids: list[tuple[ObjectId | None, ObjectId | None]] = []

    for item in payload.items:
        comp_oid = cols.parse_object_id(item.component_id, "component_id") if item.component_id else None
        analysis_oid = cols.parse_object_id(item.analysis_id, "analysis_id") if item.analysis_id else None
        if comp_oid is not None:
            comp_doc = await db[cols.DETECTED_COMPONENTS].find_one({"_id": comp_oid, "owner_id": owner_id})
            if not comp_doc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Detected component not found.")
            if analysis_oid is None:
                analysis_oid = comp_doc.get("analysis_id")
        item_meta_oids.append((comp_oid, analysis_oid))

        ref_oid, ref_dict = await _resolve_reference_for_item(
            db,
            component_category=item.component_category,
            price_reference_id=item.price_reference_id,
        )
        resolved_ref_oids.append(ref_oid)
        engine_items.append(
            {
                "component_name": item.component_name.strip(),
                "component_category": item.component_category.strip(),
                "quantity": item.quantity,
                "physical_condition": item.physical_condition,
                "reusability_assessment": item.reusability_assessment,
                "functional_verification_status": item.functional_verification_status,
                "reference_price": ref_dict,
            }
        )

    batch_result = get_ai_service().estimate_recovery_values(engine_items)

    persisted_or_ephemeral: list[RecoveryValueEstimateRead] = []
    now_ts = datetime.now(timezone.utc)

    for idx, est in enumerate(batch_result["items"]):
        ref_oid = resolved_ref_oids[idx]
        comp_oid, analysis_oid = item_meta_oids[idx]
        if payload.persist:
            doc = {
                "_id": ObjectId(),
                "owner_id": owner_id,
                "component_id": comp_oid,
                "analysis_id": analysis_oid,
                "price_reference_id": ref_oid,
                "component_name": est["component_name"],
                "component_category": est["component_category"],
                "quantity": est["quantity"],
                "physical_condition": est["physical_condition"],
                "reusability_assessment": est["reusability_assessment"],
                "functional_verification_status": est["functional_verification_status"],
                "unit_reuse_value_usd": est["unit_reuse_value_usd"],
                "unit_repair_value_usd": est["unit_repair_value_usd"],
                "unit_material_recovery_value_usd": est["unit_material_recovery_value_usd"],
                "reuse_value_usd": est["reuse_value_usd"],
                "repair_value_usd": est["repair_value_usd"],
                "material_recovery_value_usd": est["material_recovery_value_usd"],
                "recommended_pathway": est["recommended_pathway"],
                "recommended_value_usd": est["recommended_value_usd"],
                "uncertainty_low_usd": est["uncertainty_low_usd"],
                "uncertainty_high_usd": est["uncertainty_high_usd"],
                "uncertainty_percent": est["uncertainty_percent"],
                "currency": est["currency"],
                "estimation_date": est["estimation_date"],
                "price_source": est["price_source"],
                "price_reference_date": est["price_reference_date"],
                "is_demonstration_data": est["is_demonstration_data"],
                "is_trained_regression_model": est["is_trained_regression_model"],
                "model_status": est["model_status"],
                "assumptions": est["assumptions"],
                "explanation": est["explanation"],
                "disclaimer": est["disclaimer"],
                "created_at": now_ts,
                "updated_at": now_ts,
            }
            await db[cols.RECOVERY_ESTIMATIONS].insert_one(doc)
            await db[cols.RECOVERY_HISTORY].insert_one(
                {
                    "owner_id": owner_id,
                    "analysis_id": analysis_oid,
                    "image_id": None,
                    "action_type": "VALUATION",
                    "title": f"Value Estimated: {doc['component_name']} (${doc['recommended_value_usd']:.2f})",
                    "device_name": doc["component_name"],
                    "category": doc["component_category"],
                    "status": doc["recommended_pathway"],
                    "summary_metrics": {
                        "reuse_value_usd": doc["reuse_value_usd"],
                        "repair_value_usd": doc["repair_value_usd"],
                        "material_recovery_value_usd": doc["material_recovery_value_usd"],
                        "recommended_value_usd": doc["recommended_value_usd"],
                    },
                    "created_at": now_ts,
                }
            )
            persisted_or_ephemeral.append(RecoveryValueEstimateRead.model_validate(cols.serialize_doc(doc)))
        else:
            persisted_or_ephemeral.append(
                RecoveryValueEstimateRead(
                    id=str(ObjectId()),
                    owner_id=str(owner_id),
                    component_id=str(comp_oid) if comp_oid else None,
                    analysis_id=str(analysis_oid) if analysis_oid else None,
                    price_reference_id=str(ref_oid) if ref_oid else None,
                    created_at=now_ts,
                    **{k: v for k, v in est.items() if k in RecoveryValueEstimateRead.model_fields},
                )
            )

    return ValuationBatchResponse(
        component_count=batch_result["component_count"],
        total_quantity=batch_result["total_quantity"],
        total_reuse_value_usd=batch_result["total_reuse_value_usd"],
        total_repair_value_usd=batch_result["total_repair_value_usd"],
        total_material_recovery_value_usd=batch_result["total_material_recovery_value_usd"],
        total_estimated_value_usd=batch_result["total_estimated_value_usd"],
        uncertainty_low_usd=batch_result["uncertainty_low_usd"],
        uncertainty_high_usd=batch_result["uncertainty_high_usd"],
        currency=batch_result["currency"],
        estimation_date=batch_result["estimation_date"],
        price_sources=batch_result["price_sources"],
        price_reference_dates=batch_result["price_reference_dates"],
        is_demonstration_data=batch_result["is_demonstration_data"],
        is_trained_regression_model=batch_result["is_trained_regression_model"],
        model_status=batch_result["model_status"],
        comparison_breakdown=batch_result["comparison_breakdown"],
        estimates=persisted_or_ephemeral,
        disclaimer=batch_result["disclaimer"],
    )


async def list_user_valuation_history(
    db: AsyncDatabase,
    *,
    owner_id: ObjectId,
    analysis_id: str | None = None,
) -> list[RecoveryValueEstimateRead]:
    query: dict[str, Any] = {"owner_id": owner_id}
    if analysis_id:
        query["analysis_id"] = cols.parse_object_id(analysis_id, field_name="analysis_id")
    rows = await (
        db[cols.RECOVERY_ESTIMATIONS].find(query).sort("created_at", DESCENDING).to_list(length=500)
    )
    return [RecoveryValueEstimateRead.model_validate(cols.serialize_doc(r)) for r in rows]


async def delete_owned_valuation_estimate(
    db: AsyncDatabase,
    *,
    estimate_id: str,
    owner_id: ObjectId,
) -> None:
    oid = cols.parse_object_id(estimate_id, field_name="estimate_id")
    result = await db[cols.RECOVERY_ESTIMATIONS].delete_one({"_id": oid, "owner_id": owner_id})
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recovery value estimate not found.",
        )
