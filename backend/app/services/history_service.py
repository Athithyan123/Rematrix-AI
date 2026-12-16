import math
import re
from pathlib import Path
from typing import Any
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import ASCENDING, DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.db import collections as cols
from app.schemas.customer import CustomerAnalysisDetailResponse
from app.schemas.history import (
    AnalysisHistoryItem,
    HistoryEntryRead,
    PaginatedAnalysisHistoryResponse,
    PaginatedHistoryResponse,
)
from app.services.customer_service import get_customer_analysis_detail


async def list_analysis_history(
    db: AsyncDatabase,
    *,
    viewer: dict[str, Any],
    search: str | None = None,
    status_filter: str | None = None,
    disposition_filter: str | None = None,
    category: str | None = None,
    sort_by: str = "date",
    sort_order: str = "desc",
    page: int = 1,
    page_size: int = 10,
) -> PaginatedAnalysisHistoryResponse:
    query: dict[str, Any] = {}
    if viewer.get("role") == "customer":
        query["owner_id"] = viewer["_id"]

    match_terms: list[dict[str, Any]] = []
    if search and search.strip():
        term = re.escape(search.strip())
        match_terms.extend(
            [
                {"device_name": {"$regex": term, "$options": "i"}},
                {"board_type": {"$regex": term, "$options": "i"}},
                {"image_filename": {"$regex": term, "$options": "i"}},
                {"status": {"$regex": term, "$options": "i"}},
                {
                    "$expr": {
                        "$regexMatch": {
                            "input": {"$toString": "$_id"},
                            "regex": term,
                            "options": "i",
                        }
                    }
                },
            ]
        )
    if match_terms:
        query["$or"] = match_terms
    if status_filter and status_filter.strip():
        query["status"] = status_filter.strip().upper()
    if category and category.strip():
        query["board_type"] = category.strip()

    sort_fields = {
        "date": "created_at",
        "device_name": "device_name",
        "component_count": "component_count",
        "estimated_value_usd": "estimated_value_usd",
    }
    sort_field = sort_fields.get(sort_by, "created_at")
    direction = ASCENDING if sort_order.lower() == "asc" else DESCENDING
    limit = min(max(1, page_size), 100)
    skip = max(0, page - 1) * limit

    pipeline: list[dict[str, Any]] = [
        {"$match": query},
        {
            "$lookup": {
                "from": cols.DETECTED_COMPONENTS,
                "let": {"analysis_id": "$_id", "owner_id": "$owner_id"},
                "pipeline": [
                    {
                        "$match": {
                            "$expr": {
                                "$and": [
                                    {"$eq": ["$analysis_id", "$$analysis_id"]},
                                    {"$eq": ["$owner_id", "$$owner_id"]},
                                ]
                            }
                        }
                    }
                ],
                "as": "components",
            }
        },
        {
            "$lookup": {
                "from": cols.REUSABILITY_PREDICTIONS,
                "let": {"analysis_id": "$_id", "owner_id": "$owner_id"},
                "pipeline": [
                    {
                        "$match": {
                            "$expr": {
                                "$and": [
                                    {"$eq": ["$analysis_id", "$$analysis_id"]},
                                    {"$eq": ["$owner_id", "$$owner_id"]},
                                ]
                            }
                        }
                    },
                    {"$sort": {"created_at": DESCENDING, "_id": DESCENDING}},
                    {"$group": {"_id": "$component_id", "prediction": {"$first": "$$ROOT"}}},
                    {"$replaceRoot": {"newRoot": "$prediction"}},
                ],
                "as": "predictions",
            }
        },
        {
            "$lookup": {
                "from": cols.AI_RECOMMENDATIONS,
                "let": {"analysis_id": "$_id", "owner_id": "$owner_id"},
                "pipeline": [
                    {
                        "$match": {
                            "$expr": {
                                "$and": [
                                    {"$eq": ["$analysis_id", "$$analysis_id"]},
                                    {"$eq": ["$owner_id", "$$owner_id"]},
                                ]
                            }
                        }
                    },
                    {"$sort": {"created_at": DESCENDING}},
                    {"$limit": 1},
                ],
                "as": "recommendations",
            }
        },
        {
            "$lookup": {
                "from": cols.RECOVERY_ESTIMATIONS,
                "let": {"analysis_id": "$_id", "owner_id": "$owner_id"},
                "pipeline": [
                    {
                        "$match": {
                            "$expr": {
                                "$and": [
                                    {"$eq": ["$analysis_id", "$$analysis_id"]},
                                    {"$eq": ["$owner_id", "$$owner_id"]},
                                ]
                            }
                        }
                    },
                    {"$sort": {"created_at": DESCENDING}},
                    {"$limit": 1},
                ],
                "as": "valuations",
            }
        },
        {
            "$addFields": {
                "component_count": {"$size": "$components"},
                "estimated_value_usd": {
                    "$round": [
                        {
                            "$sum": {
                                "$map": {
                                    "input": "$predictions",
                                    "as": "prediction",
                                    "in": {"$ifNull": ["$$prediction.estimated_value_usd", 0]},
                                }
                            }
                        },
                        2,
                    ]
                },
                "direct_reuse_count": {
                    "$size": {
                        "$filter": {
                            "input": "$predictions",
                            "as": "prediction",
                            "cond": {"$eq": ["$$prediction.disposition", "DIRECT_REUSE"]},
                        }
                    }
                },
                "refurbish_count": {
                    "$size": {
                        "$filter": {
                            "input": "$predictions",
                            "as": "prediction",
                            "cond": {"$eq": ["$$prediction.disposition", "REFURBISH"]},
                        }
                    }
                },
                "untrained_prediction_count": {
                    "$size": {
                        "$filter": {
                            "input": "$predictions",
                            "as": "prediction",
                            "cond": {
                                "$ne": [
                                    {"$ifNull": ["$$prediction.is_trained_model", False]},
                                    True,
                                ]
                            },
                        }
                    }
                },
                "recommended_method": {
                    "$ifNull": [
                        {"$arrayElemAt": ["$recommendations.recommended_pathway", 0]},
                        {"$arrayElemAt": ["$valuations.recommended_pathway", 0]},
                    ]
                },
            }
        },
        {
            "$addFields": {
                "reusability_disposition": {
                    "$switch": {
                        "branches": [
                            {"case": {"$gt": ["$direct_reuse_count", 0]}, "then": "DIRECT_REUSE"},
                            {"case": {"$gt": ["$refurbish_count", 0]}, "then": "REFURBISH"},
                        ],
                        "default": {
                            "$cond": [
                                {"$gt": ["$component_count", 0]},
                                "MATERIAL_RECYCLE",
                                "PENDING",
                            ]
                        },
                    }
                }
            }
        },
    ]

    if sort_by == "reusability_status":
        sort_field = "reusability_disposition"

    pipeline.extend(
        [
            {
                "$addFields": {
                    "reusability_status": {
                        "$switch": {
                            "branches": [
                                {
                                    "case": {"$gt": ["$untrained_prediction_count", 0]},
                                    "then": "Visual estimate only — electrical testing required",
                                },
                                {
                                    "case": {"$eq": ["$reusability_disposition", "DIRECT_REUSE"]},
                                    "then": {"$concat": [{"$toString": "$direct_reuse_count"}, " Reusable"]},
                                },
                                {
                                    "case": {"$eq": ["$reusability_disposition", "REFURBISH"]},
                                    "then": {"$concat": [{"$toString": "$refurbish_count"}, " Refurbishable"]},
                                },
                                {
                                    "case": {"$eq": ["$reusability_disposition", "MATERIAL_RECYCLE"]},
                                    "then": "Material Recycle",
                                },
                            ],
                            "default": "Pending Analysis",
                        }
                    },
                    "recommended_method": {
                        "$cond": [
                            {"$gt": ["$untrained_prediction_count", 0]},
                            "Visual estimate only — electrical testing required",
                            {"$ifNull": ["$recommended_method", "$reusability_disposition"]},
                        ]
                    },
                }
            },
        ]
    )

    if disposition_filter and disposition_filter.strip().upper() in {
        "DIRECT_REUSE",
        "REFURBISH",
        "MATERIAL_RECYCLE",
        "PENDING",
    }:
        pipeline.append({"$match": {"reusability_disposition": disposition_filter.strip().upper()}})

    pipeline.extend(
        [
            {
                "$project": {
                    "components": 0,
                    "predictions": 0,
                    "recommendations": 0,
                    "valuations": 0,
                    "direct_reuse_count": 0,
                    "refurbish_count": 0,
                    "untrained_prediction_count": 0,
                }
            },
            {
                "$facet": {
                    "items": [
                        {"$sort": {sort_field: direction, "_id": DESCENDING}},
                        {"$skip": skip},
                        {"$limit": limit},
                    ],
                    "total": [{"$count": "count"}],
                }
            },
        ]
    )

    cursor = await db[cols.ANALYSES].aggregate(pipeline)
    result = await cursor.to_list(length=1)
    facet = result[0] if result else {"items": [], "total": []}
    total = int(facet["total"][0]["count"]) if facet["total"] else 0
    records = facet["items"]

    analysis_ids = [record["_id"] for record in records]
    owner_ids = list({record["owner_id"] for record in records})
    image_ids = [record["image_id"] for record in records if record.get("image_id")]
    related_ids = list(dict.fromkeys([*analysis_ids, *image_ids]))

    collection_query: dict[str, Any] = {
        "customer_id": {"$in": owner_ids},
        "scan_id": {"$in": related_ids},
    }
    collection_rows = (
        await db[cols.COLLECTION_REQUESTS]
        .find(collection_query)
        .sort("created_at", DESCENDING)
        .to_list(length=1000)
    ) if related_ids else []
    collections_by_scan: dict[ObjectId, list[dict[str, Any]]] = {}
    collection_ids: list[ObjectId] = []
    for collection in collection_rows:
        collection_ids.append(collection["_id"])
        collections_by_scan.setdefault(collection["scan_id"], []).append(collection)

    delivery_clauses: list[dict[str, Any]] = []
    if analysis_ids:
        delivery_clauses.append({"analysis_id": {"$in": analysis_ids}})
    if collection_ids:
        delivery_clauses.append({"collection_request_id": {"$in": collection_ids}})
    delivery_rows = (
        await db[cols.DELIVERY_REQUESTS]
        .find({"$or": delivery_clauses})
        .sort("created_at", DESCENDING)
        .to_list(length=1000)
    ) if delivery_clauses else []
    deliveries_by_analysis: dict[ObjectId, list[dict[str, Any]]] = {}
    for delivery in delivery_rows:
        analysis_ref = delivery.get("analysis_id")
        if analysis_ref:
            deliveries_by_analysis.setdefault(analysis_ref, []).append(delivery)
        for collection in collection_rows:
            if delivery.get("collection_request_id") == collection["_id"]:
                deliveries_by_analysis.setdefault(collection.get("scan_id"), []).append(delivery)

    items: list[AnalysisHistoryItem] = []
    for record in records:
        analysis_id = record["_id"]
        linked_collections: list[dict[str, Any]] = []
        for key in (analysis_id, record.get("image_id")):
            if key:
                linked_collections.extend(collections_by_scan.get(key, []))
        linked_deliveries = deliveries_by_analysis.get(analysis_id, [])
        if not linked_deliveries and record.get("image_id"):
            linked_deliveries = deliveries_by_analysis.get(record["image_id"], [])
        items.append(
            AnalysisHistoryItem(
                analysis_id=str(analysis_id),
                image_id=str(record["image_id"]) if record.get("image_id") else None,
                short_id=str(analysis_id)[-8:].upper(),
                device_name=record.get("device_name", "E-waste analysis"),
                board_type=record.get("board_type", "Unknown"),
                component_count=int(record.get("component_count", 0)),
                reusability_status=record.get("reusability_status", "Pending Analysis"),
                reusability_disposition=record.get("reusability_disposition", "PENDING"),
                estimated_value_usd=float(record.get("estimated_value_usd", 0.0)),
                recommended_method=str(record.get("recommended_method", "Pending recommendation")),
                date=record["created_at"],
                status=record.get("status", "UNKNOWN"),
                collection_requests=[
                    {
                        "id": str(collection["_id"]),
                        "status": collection.get("status", "UNKNOWN"),
                        "created_at": collection.get("created_at"),
                        "device_name": collection.get("device_name"),
                    }
                    for collection in linked_collections
                ],
                delivery_requests=[
                    {
                        "id": str(delivery["_id"]),
                        "status": delivery.get("status", "UNKNOWN"),
                        "recycler_name": delivery.get("recycler_name"),
                        "created_at": delivery.get("created_at"),
                    }
                    for delivery in linked_deliveries
                ],
            )
        )

    return PaginatedAnalysisHistoryResponse(
        total=total,
        page=page,
        page_size=limit,
        total_pages=max(1, math.ceil(total / limit)) if total else 1,
        items=items,
    )


async def _get_report_records(
    db: AsyncDatabase,
    *,
    analysis_id: str,
    viewer: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    analysis_oid = cols.parse_object_id(analysis_id, field_name="analysis_id")
    query: dict[str, Any] = {"_id": analysis_oid}
    if viewer.get("role") == "customer":
        query["owner_id"] = viewer["_id"]

    analysis = await db[cols.ANALYSES].find_one(query)
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found.")

    image = None
    if analysis.get("image_id"):
        image = await db[cols.UPLOADED_IMAGES].find_one(
            {"_id": analysis["image_id"], "owner_id": analysis["owner_id"]}
        )
    return analysis, image


async def get_analysis_history_image_path(
    db: AsyncDatabase,
    *,
    analysis_id: str,
    viewer: dict[str, Any],
) -> tuple[Path, str]:
    from app.services.scan_service import resolve_scan_image_path

    analysis, image = await _get_report_records(db, analysis_id=analysis_id, viewer=viewer)
    if not image:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Uploaded image record not found.")
    return resolve_scan_image_path(image), image.get("mime_type", "application/octet-stream")


async def get_analysis_history_detail(
    db: AsyncDatabase,
    *,
    analysis_id: str,
    viewer: dict[str, Any],
) -> tuple[dict[str, Any], Any | None]:
    from app.services.scan_service import resolve_scan_image_path

    analysis, image = await _get_report_records(db, analysis_id=analysis_id, viewer=viewer)
    owner_id = analysis["owner_id"]
    analysis_oid = analysis["_id"]
    components = await (
        db[cols.DETECTED_COMPONENTS]
        .find({"analysis_id": analysis_oid, "owner_id": owner_id})
        .sort("created_at", DESCENDING)
        .to_list(length=500)
    )
    component_ids = [component["_id"] for component in components]

    predictions = await (
        db[cols.REUSABILITY_PREDICTIONS]
        .find({"analysis_id": analysis_oid, "owner_id": owner_id})
        .sort("created_at", DESCENDING)
        .to_list(length=1000)
    )
    prediction_by_component: dict[ObjectId, dict[str, Any]] = {}
    for prediction in predictions:
        prediction_by_component.setdefault(prediction["component_id"], prediction)

    assessment_query: dict[str, Any] = {"owner_id": owner_id}
    if component_ids:
        assessment_query["$or"] = [
            {"component_id": {"$in": component_ids}},
            {"component_detection_id": {"$in": component_ids}},
        ]
    else:
        assessment_query["component_id"] = None
    assessments = await (
        db[cols.CONDITION_ASSESSMENTS]
        .find(assessment_query)
        .sort("created_at", DESCENDING)
        .to_list(length=1000)
    )
    assessment_by_component: dict[ObjectId, dict[str, Any]] = {}
    for assessment in assessments:
        component_id = assessment.get("component_id") or assessment.get("component_detection_id")
        if component_id:
            assessment_by_component.setdefault(component_id, assessment)

    recommendations = await (
        db[cols.AI_RECOMMENDATIONS]
        .find({"analysis_id": analysis_oid, "owner_id": owner_id})
        .sort("created_at", DESCENDING)
        .to_list(length=500)
    )
    recommendation_by_component: dict[ObjectId, dict[str, Any]] = {}
    for recommendation in recommendations:
        component_id = recommendation.get("component_id")
        if component_id:
            recommendation_by_component.setdefault(component_id, recommendation)

    valuation_rows = await (
        db[cols.RECOVERY_ESTIMATIONS]
        .find({"analysis_id": analysis_oid, "owner_id": owner_id})
        .sort("created_at", DESCENDING)
        .to_list(length=1000)
    )
    price_reference_ids = list(
        {row["price_reference_id"] for row in valuation_rows if row.get("price_reference_id")}
    )
    price_references = (
        await db[cols.PRICE_REFERENCES]
        .find(
            {
                "$or": [
                    {"_id": {"$in": price_reference_ids}},
                    {"component_category": {"$in": list({component.get("category") for component in components})}},
                ]
            }
        )
        .to_list(length=100)
    ) if price_reference_ids or components else []
    references_by_id = {reference["_id"]: reference for reference in price_references}
    references_by_category = {
        reference.get("component_category", "").strip().lower(): reference
        for reference in price_references
        if reference.get("component_category")
    }

    related_scan_ids = [analysis_oid]
    if analysis.get("image_id"):
        related_scan_ids.append(analysis["image_id"])
    collection_rows = await (
        db[cols.COLLECTION_REQUESTS]
        .find({"customer_id": owner_id, "scan_id": {"$in": related_scan_ids}})
        .sort("created_at", DESCENDING)
        .to_list(length=500)
    )
    collection_ids = [collection["_id"] for collection in collection_rows]
    delivery_clauses: list[dict[str, Any]] = [{"analysis_id": analysis_oid}]
    if collection_ids:
        delivery_clauses.append({"collection_request_id": {"$in": collection_ids}})
    delivery_rows = await (
        db[cols.DELIVERY_REQUESTS]
        .find({"$or": delivery_clauses, "customer_id": owner_id})
        .sort("created_at", DESCENDING)
        .to_list(length=500)
    )

    owner = await db[cols.USERS].find_one({"_id": owner_id})
    component_results = []
    for component in components:
        component_id = component["_id"]
        prediction = prediction_by_component.get(component_id)
        assessment = assessment_by_component.get(component_id)
        recommendation = recommendation_by_component.get(component_id)
        component_results.append(
            {
                "id": str(component_id),
                "name": component.get("label", "Unidentified component"),
                "category": component.get("category", "Unknown"),
                "class_id": component.get("class_id"),
                "model_class": component.get("model_class"),
                "model_class_id": component.get("model_class_id"),
                "canonical_category": component.get("canonical_category"),
                "canonical_class_id": component.get("canonical_class_id"),
                "confidence": component.get("confidence"),
                "condition": component.get("surface_condition", "Unknown"),
                "defect_probability": component.get("defect_probability"),
                "bbox": component.get("bbox", {}),
                "condition_assessment": {
                    "visual_condition": assessment.get("visual_condition"),
                    "electrical_status": assessment.get("electrical_status"),
                    "reusability_category": assessment.get("reusability_category"),
                    "explanation": assessment.get("explanation"),
                    "suggested_next_action": assessment.get("suggested_next_action"),
                } if assessment else None,
                "reusability": {
                    "score": prediction.get("reusability_score"),
                    "disposition": prediction.get("disposition"),
                    "estimated_value_usd": prediction.get("estimated_value_usd", 0.0),
                    "rationale": prediction.get("rationale"),
                    "model_version": prediction.get("model_version"),
                    "is_trained_model": prediction.get("is_trained_model"),
                } if prediction else None,
                "recommendation": {
                    "pathway": recommendation.get("recommended_pathway"),
                    "next_action": recommendation.get("recommended_next_action"),
                    "explanation": recommendation.get("explanation_summary"),
                    "model_status": recommendation.get("model_status"),
                } if recommendation else None,
                "price_reference": {
                    "item_label": references_by_category.get(component.get("category", "").strip().lower(), {}).get("item_label"),
                    "price_source": references_by_category.get(component.get("category", "").strip().lower(), {}).get("price_source"),
                    "reference_date": references_by_category.get(component.get("category", "").strip().lower(), {}).get("reference_date"),
                    "reuse_reference_unit_usd": references_by_category.get(component.get("category", "").strip().lower(), {}).get("reuse_reference_unit_usd"),
                    "notes": references_by_category.get(component.get("category", "").strip().lower(), {}).get("notes"),
                    "is_demonstration_data": references_by_category.get(component.get("category", "").strip().lower(), {}).get("is_demonstration_data"),
                } if references_by_category.get(component.get("category", "").strip().lower()) else None,
            }
        )

    total_recovery_value = round(
        sum(float((component.get("reusability") or {}).get("estimated_value_usd", 0.0)) for component in component_results),
        2,
    )
    context = {
        "analysis": {
            "analysis_id": str(analysis_oid),
            "image_id": str(analysis["image_id"]) if analysis.get("image_id") else None,
            "device_name": analysis.get("device_name", "E-waste analysis"),
            "board_type": analysis.get("board_type", "Unknown"),
            "image_filename": analysis.get("image_filename") or (image or {}).get("image_filename"),
            "status": analysis.get("status", "UNKNOWN"),
            "model_mode": analysis.get("model_mode"),
            "model_name": analysis.get("model_name"),
            "model_class_names": analysis.get("model_class_names", []),
            "component_counts": analysis.get("component_counts", {}),
            "analysis_message": analysis.get("analysis_message"),
            "ai_available": analysis.get("ai_available"),
            "created_at": analysis.get("created_at"),
        },
        "customer": {
            "full_name": owner.get("full_name", "Unknown") if owner else "Unknown",
            "email": owner.get("email", "Not available") if owner else "Not available",
            "mobile_number": owner.get("mobile_number", "Not provided") if owner else "Not provided",
        },
        "image_path": str(resolve_scan_image_path(image)) if image else None,
        "components": component_results,
        "reusability_summary": {
            "component_count": len(component_results),
            "estimated_recovery_value_usd": total_recovery_value,
        },
        "recommendations": [
            {
                "component_name": row.get("component_name", "Component"),
                "recommended_pathway": row.get("recommended_pathway"),
                "recommended_next_action": row.get("recommended_next_action"),
                "explanation_summary": row.get("explanation_summary"),
                "active_algorithm": row.get("active_algorithm"),
                "model_status": row.get("model_status"),
                "transparency_notice": row.get("transparency_notice"),
            }
            for row in recommendations
        ],
        "valuations": [
            {
                "component_name": row.get("component_name"),
                "component_category": row.get("component_category"),
                "recommended_pathway": row.get("recommended_pathway"),
                "recommended_value_usd": row.get("recommended_value_usd"),
                "currency": row.get("currency"),
                "price_source": row.get("price_source"),
                "price_reference_date": row.get("price_reference_date"),
                "is_demonstration_data": row.get("is_demonstration_data"),
                "is_trained_regression_model": row.get("is_trained_regression_model"),
                "assumptions": row.get("assumptions", []),
                "explanation": row.get("explanation"),
                "disclaimer": row.get("disclaimer"),
                "reference": {
                    "item_label": references_by_id.get(row.get("price_reference_id"), {}).get("item_label"),
                    "price_source": references_by_id.get(row.get("price_reference_id"), {}).get("price_source"),
                    "reference_date": references_by_id.get(row.get("price_reference_id"), {}).get("reference_date"),
                    "notes": references_by_id.get(row.get("price_reference_id"), {}).get("notes"),
                } if row.get("price_reference_id") else None,
            }
            for row in valuation_rows
        ],
        "collection_requests": [
            {
                "id": str(row["_id"]),
                "device_name": row.get("device_name"),
                "status": row.get("status"),
                "created_at": row.get("created_at"),
                "preferred_pickup_date": row.get("preferred_pickup_date"),
                "matched_recycler_name": row.get("matched_recycler_name"),
            }
            for row in collection_rows
        ],
        "delivery_requests": [
            {
                "id": str(row["_id"]),
                "batch_title": row.get("batch_title"),
                "status": row.get("status"),
                "recycler_name": row.get("recycler_name"),
                "status_notes": row.get("status_notes"),
                "created_at": row.get("created_at"),
            }
            for row in delivery_rows
        ],
    }
    return context, image


async def list_recovery_history(
    db: AsyncDatabase,
    *,
    owner_id: ObjectId,
    search: str | None = None,
    action_type: str | None = None,
    category: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> PaginatedHistoryResponse:
    query: dict[str, Any] = {"owner_id": owner_id}
    if action_type and action_type.strip():
        query["action_type"] = action_type.strip().upper()
    if category and category.strip():
        query["category"] = category.strip()
    if search and search.strip():
        pattern = {"$regex": search.strip(), "$options": "i"}
        query["$or"] = [
            {"title": pattern},
            {"device_name": pattern},
            {"category": pattern},
            {"status": pattern},
        ]

    total = await db[cols.RECOVERY_HISTORY].count_documents(query)
    limit = min(max(1, page_size), 100)
    skip = max(0, (page - 1) * limit)

    rows = await (
        db[cols.RECOVERY_HISTORY]
        .find(query)
        .sort("created_at", DESCENDING)
        .skip(skip)
        .limit(limit)
        .to_list(length=limit)
    )
    total_pages = max(1, math.ceil(total / limit)) if total > 0 else 1
    items = [HistoryEntryRead.model_validate(cols.serialize_doc(r)) for r in rows]
    return PaginatedHistoryResponse(
        total=total,
        page=page,
        page_size=limit,
        total_pages=total_pages,
        items=items,
    )


async def get_history_analysis_detail(
    db: AsyncDatabase,
    *,
    analysis_id: str,
    owner_id: ObjectId,
) -> CustomerAnalysisDetailResponse:
    return await get_customer_analysis_detail(db=db, scan_or_analysis_id=analysis_id, customer_id=owner_id)
