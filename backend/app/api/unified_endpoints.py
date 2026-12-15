"""Unified REST endpoints under `/api` integrating every ReMatriX AI module with MongoDB."""

import math
from typing import Any
from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from pymongo.asynchronous.database import AsyncDatabase
from starlette.concurrency import run_in_threadpool

from app.api.deps import get_current_active_user, require_roles
from app.db import collections as cols
from app.db.mongodb import get_db
from app.schemas.component import ComponentRead, ExplainabilityResponse
from app.schemas.condition_assessment import ConditionAssessmentRead
from app.schemas.customer import (
    CustomerAnalysisDetailResponse,
    CustomerComponentItem,
    CustomerDashboardResponse,
    VerifiedRecyclerDirectoryItem,
)
from app.schemas.history import PaginatedAnalysisHistoryResponse, PaginatedHistoryResponse
from app.schemas.recommendation import (
    RecommendationHistoryResponse,
    RecommendationRequest,
    RecoveryRecommendationRead,
)
from app.schemas.reusability import ReusabilityPredictionRead, ReusabilityPredictRequest
from app.schemas.scan import PCBScanRead, ScanAnalysisResponse
from app.schemas.valuation import ValuationBatchRequest, ValuationBatchResponse, ValuationEstimateItemInput
from app.services.assessment_service import (
    create_condition_assessment,
    get_owned_assessment,
    serialize_assessment,
)
from app.services.customer_service import (
    build_customer_dashboard,
    get_customer_analysis_detail,
    list_customer_components,
)
from app.services.history_service import (
    get_analysis_history_detail,
    get_analysis_history_image_path,
    get_history_analysis_detail,
    list_analysis_history,
    list_recovery_history,
)
from app.services.recommendation_service import (
    generate_recovery_recommendation,
    list_user_recommendations,
    summarize_pathway_distribution,
)
from app.services.reusability_service import get_component_reusability, predict_component_reusability
from app.services.scan_service import (
    get_owned_scan,
    list_owned_scans,
    resolve_scan_image_path,
    run_scan_analysis,
    save_pcb_scan,
    serialize_upload_doc,
)
from app.services.valuation_service import list_user_valuation_history, run_recovery_value_estimation

router = APIRouter()


class ComponentConditionBody(BaseModel):
    visible_damage_indicators: list[str] = Field(default_factory=list)
    physical_inspection: dict[str, Any] = Field(default_factory=dict)
    functional_test_info: dict[str, Any] = Field(default_factory=dict)
    component_name: str | None = None
    component_category: str | None = None


class ComponentRecoveryEstimateBody(BaseModel):
    quantity: int = Field(default=1, ge=1, le=10000)
    physical_condition: str = Field(default="Minor Wear / Fair", min_length=2, max_length=80)
    reusability_assessment: str = Field(default="Requires Inspection", min_length=2, max_length=80)
    functional_verification_status: str = Field(default="NOT_VERIFIED_PHOTO_ONLY", min_length=2, max_length=60)
    price_reference_id: str | None = None
    persist: bool = True


class AnalysisRecommendationBody(BaseModel):
    preferred_algorithm: str = Field(default="auto", pattern="^(auto|random_forest|xgboost)$")
    physical_condition: str | None = None
    functional_test_status: str = Field(default="NOT_VERIFIED_PHOTO_ONLY")
    reusability_assessment: str | None = None
    estimated_recovery_value_usd: float | None = Field(default=None, ge=0.0)
    damage_indicator_count: int = Field(default=0, ge=0, le=20)
    severe_damage_present: bool = False
    persist: bool = True


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@router.get("/dashboard/summary", response_model=CustomerDashboardResponse)
async def unified_dashboard_summary(
    current_user: dict = Depends(require_roles("customer")),
    db: AsyncDatabase = Depends(get_db),
) -> CustomerDashboardResponse:
    return await build_customer_dashboard(db=db, customer=current_user)


@router.get("/dashboard/recent-activity")
async def unified_dashboard_recent_activity(
    current_user: dict = Depends(require_roles("customer")),
    db: AsyncDatabase = Depends(get_db),
) -> dict[str, Any]:
    dashboard = await build_customer_dashboard(db=db, customer=current_user)
    history = await list_recovery_history(db=db, owner_id=current_user["_id"], page=1, page_size=10)
    return {
        "recent_analyses": dashboard.recent_analyses,
        "recent_collection_requests": dashboard.recent_collection_requests,
        "recent_notifications": dashboard.recent_notifications,
        "history_events": history.items,
    }


# ---------------------------------------------------------------------------
# Image Uploads
# ---------------------------------------------------------------------------
@router.post("/uploads", response_model=PCBScanRead, status_code=status.HTTP_201_CREATED)
async def unified_upload_image(
    file: UploadFile = File(...),
    board_name: str | None = Form(default=None),
    board_type: str | None = Form(default="Circuit boards"),
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> PCBScanRead:
    scan = await save_pcb_scan(
        db=db,
        owner=current_user,
        file=file,
        board_name=board_name,
        board_type=board_type,
    )
    return serialize_upload_doc(scan)


@router.get("/uploads")
async def unified_list_uploads(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    category: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> dict[str, Any]:
    owner_oid = current_user["_id"]
    query: dict[str, Any] = {"owner_id": owner_oid}
    if category and category.strip():
        query["board_type"] = category.strip()
    if status_filter and status_filter.strip():
        query["status"] = status_filter.strip().upper()

    total = await db[cols.UPLOADED_IMAGES].count_documents(query)
    skip = (page - 1) * page_size
    docs = await list_owned_scans(
        db=db,
        owner_id=owner_oid,
        limit=page_size,
        offset=skip,
        category=category,
        status_filter=status_filter,
    )
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)) if total else 1,
        "items": [serialize_upload_doc(d) for d in docs],
    }


@router.get("/uploads/{image_id}", response_model=PCBScanRead)
async def unified_get_upload(
    image_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> PCBScanRead:
    scan = await get_owned_scan(db=db, scan_or_analysis_id=image_id, owner_id=current_user["_id"])
    return serialize_upload_doc(scan)


@router.get("/uploads/{image_id}/file")
async def unified_get_upload_file(
    image_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> FileResponse:
    scan = await get_owned_scan(db=db, scan_or_analysis_id=image_id, owner_id=current_user["_id"])
    path = resolve_scan_image_path(scan)
    return FileResponse(path=str(path), media_type=scan["mime_type"], filename=scan["image_filename"])


# ---------------------------------------------------------------------------
# AI Analysis & Component Identification
# ---------------------------------------------------------------------------
@router.post("/analysis/{image_id}", response_model=ScanAnalysisResponse)
async def unified_run_analysis(
    image_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ScanAnalysisResponse:
    scan = await get_owned_scan(db=db, scan_or_analysis_id=image_id, owner_id=current_user["_id"])
    result = await run_scan_analysis(db=db, scan=scan)
    return ScanAnalysisResponse(**result)


@router.get("/analysis/{analysis_id}", response_model=CustomerAnalysisDetailResponse)
async def unified_get_analysis(
    analysis_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> CustomerAnalysisDetailResponse:
    return await get_customer_analysis_detail(
        db=db,
        scan_or_analysis_id=analysis_id,
        customer_id=current_user["_id"],
    )


@router.get("/components", response_model=list[CustomerComponentItem])
async def unified_list_all_components(
    scan_id: str | None = None,
    analysis_id: str | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> list[CustomerComponentItem]:
    return await list_customer_components(
        db=db,
        customer_id=current_user["_id"],
        analysis_or_scan_id=analysis_id or scan_id,
        limit=limit,
    )


@router.get("/components/detail/{component_id}", response_model=ComponentRead)
async def unified_get_component_detail(
    component_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ComponentRead:
    comp_oid = cols.parse_object_id(component_id, field_name="component_id")
    component = await db[cols.DETECTED_COMPONENTS].find_one(
        {"_id": comp_oid, "owner_id": current_user["_id"]}
    )
    if not component:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Component not found.")
    data = cols.serialize_doc(component) or {}
    data["scan_id"] = data.get("image_id") or data.get("analysis_id")
    return ComponentRead.model_validate(data)


@router.get("/components/{analysis_id}", response_model=list[CustomerComponentItem])
async def unified_get_components_for_analysis(
    analysis_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> list[CustomerComponentItem]:
    """Return identified components linked to an analysis or image ID."""
    return await list_customer_components(
        db=db,
        customer_id=current_user["_id"],
        analysis_or_scan_id=analysis_id,
    )


@router.get("/assessments/{assessment_id}/explain", response_model=ExplainabilityResponse)
async def unified_explain_assessment(
    assessment_id: str,
    method: str = Query(default="shap", pattern="^(shap|lime)$"),
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ExplainabilityResponse:
    oid = cols.parse_object_id(assessment_id, field_name="assessment_id")
    prediction = await db[cols.REUSABILITY_PREDICTIONS].find_one(
        {"$or": [{"_id": oid}, {"component_id": oid}], "owner_id": current_user["_id"]},
    )
    if not prediction:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    attributions = (
        prediction.get("shap_values") if method == "shap" else prediction.get("lime_explanation")
    ) or []
    return ExplainabilityResponse(
        assessment_id=str(prediction["_id"]),
        method=method,
        reusability_score=float(prediction["reusability_score"]),
        disposition=prediction["disposition"],
        attributions=attributions,
        rationale=prediction.get("rationale"),
    )


# ---------------------------------------------------------------------------
# Condition Assessment (Component-Linked REST Routes)
# ---------------------------------------------------------------------------
@router.post("/assessment/{component_id}", response_model=ConditionAssessmentRead, status_code=status.HTTP_201_CREATED)
async def unified_assess_component(
    component_id: str,
    payload: ComponentConditionBody = Body(default_factory=ComponentConditionBody),
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ConditionAssessmentRead:
    comp_oid = cols.parse_object_id(component_id, field_name="component_id")
    comp_doc = await db[cols.DETECTED_COMPONENTS].find_one(
        {"_id": comp_oid, "owner_id": current_user["_id"]}
    )
    if not comp_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Detected component not found.")

    record = await create_condition_assessment(
        db=db,
        owner=current_user,
        component_name=payload.component_name or comp_doc["label"],
        component_category=payload.component_category or comp_doc["category"],
        image=None,
        visible_damage_indicators=payload.visible_damage_indicators,
        physical_inspection=payload.physical_inspection,
        functional_test_info=payload.functional_test_info,
        component_id=component_id,
    )
    return serialize_assessment(record)


@router.get("/assessment/{component_id}", response_model=ConditionAssessmentRead)
async def unified_get_component_assessment(
    component_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ConditionAssessmentRead:
    item = await get_owned_assessment(
        db=db,
        assessment_or_component_id=component_id,
        owner_id=current_user["_id"],
    )
    return serialize_assessment(item)


# ---------------------------------------------------------------------------
# Reusability Prediction
# ---------------------------------------------------------------------------
@router.post("/reusability/{component_id}", response_model=ReusabilityPredictionRead, status_code=status.HTTP_201_CREATED)
async def unified_predict_reusability(
    component_id: str,
    payload: ReusabilityPredictRequest = Body(default_factory=ReusabilityPredictRequest),
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ReusabilityPredictionRead:
    return await predict_component_reusability(
        db=db,
        component_id=component_id,
        owner_id=current_user["_id"],
        payload=payload,
    )


@router.get("/reusability/{component_id}", response_model=ReusabilityPredictionRead)
async def unified_get_reusability(
    component_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ReusabilityPredictionRead:
    return await get_component_reusability(
        db=db,
        component_id=component_id,
        owner_id=current_user["_id"],
    )


# ---------------------------------------------------------------------------
# Recovery Value Estimation
# ---------------------------------------------------------------------------
@router.post("/recovery/estimate/{component_id}", response_model=ValuationBatchResponse, status_code=status.HTTP_201_CREATED)
async def unified_estimate_component_recovery(
    component_id: str,
    payload: ComponentRecoveryEstimateBody = Body(default_factory=ComponentRecoveryEstimateBody),
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ValuationBatchResponse:
    comp_oid = cols.parse_object_id(component_id, field_name="component_id")
    comp_doc = await db[cols.DETECTED_COMPONENTS].find_one(
        {"_id": comp_oid, "owner_id": current_user["_id"]}
    )
    if not comp_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Detected component not found.")

    batch_req = ValuationBatchRequest(
        persist=payload.persist,
        items=[
            ValuationEstimateItemInput(
                component_id=component_id,
                analysis_id=str(comp_doc["analysis_id"]) if comp_doc.get("analysis_id") else None,
                component_name=comp_doc["label"],
                component_category=comp_doc["category"],
                quantity=payload.quantity,
                physical_condition=payload.physical_condition,
                reusability_assessment=payload.reusability_assessment,
                functional_verification_status=payload.functional_verification_status,
                price_reference_id=payload.price_reference_id,
            )
        ],
    )
    return await run_recovery_value_estimation(
        db=db,
        owner_id=current_user["_id"],
        payload=batch_req,
    )


@router.get("/recovery/{analysis_id}")
async def unified_get_analysis_recovery(
    analysis_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> dict[str, Any]:
    owner_oid = current_user["_id"]
    a_oid = cols.parse_object_id(analysis_id, field_name="analysis_id")
    analysis = await db[cols.ANALYSES].find_one(
        {"$or": [{"_id": a_oid}, {"image_id": a_oid}], "owner_id": owner_oid}
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found.")

    resolved_aid = str(analysis["_id"])
    estimations = await list_user_valuation_history(
        db=db,
        owner_id=owner_oid,
        analysis_id=resolved_aid,
    )
    return {
        "analysis_id": resolved_aid,
        "device_name": analysis["device_name"],
        "recovery_plan": analysis.get("recovery_summary") or {},
        "total_estimations": len(estimations),
        "estimations": estimations,
    }


# ---------------------------------------------------------------------------
# Explainable AI Recommendations (Analysis-Linked REST Routes)
# ---------------------------------------------------------------------------
@router.post(
    "/recommendations/{analysis_id}",
    response_model=list[RecoveryRecommendationRead],
    status_code=status.HTTP_201_CREATED,
)
async def unified_recommend_for_analysis(
    analysis_id: str,
    payload: AnalysisRecommendationBody = Body(default_factory=AnalysisRecommendationBody),
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> list[RecoveryRecommendationRead]:
    owner_oid = current_user["_id"]
    a_oid = cols.parse_object_id(analysis_id, field_name="analysis_id")
    analysis = await db[cols.ANALYSES].find_one(
        {"$or": [{"_id": a_oid}, {"image_id": a_oid}], "owner_id": owner_oid}
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found.")

    resolved_aid = analysis["_id"]
    comps = await db[cols.DETECTED_COMPONENTS].find(
        {"analysis_id": resolved_aid, "owner_id": owner_oid}
    ).to_list(length=100)

    if not comps:
        # Still provide transparent recommendation based on the device analysis record metadata itself
        rec = await generate_recovery_recommendation(
            db=db,
            owner_id=owner_oid,
            payload=RecommendationRequest(
                analysis_id=str(resolved_aid),
                component_name=analysis["device_name"],
                component_category=analysis["board_type"],
                physical_condition=payload.physical_condition or "Minor Wear / Fair",
                functional_test_status=payload.functional_test_status,
                reusability_assessment=payload.reusability_assessment or "Requires Inspection",
                estimated_recovery_value_usd=payload.estimated_recovery_value_usd or 0.0,
                damage_indicator_count=payload.damage_indicator_count,
                severe_damage_present=payload.severe_damage_present,
                preferred_algorithm=payload.preferred_algorithm,
                persist=payload.persist,
            ),
        )
        return [rec]

    preds = await db[cols.REUSABILITY_PREDICTIONS].find({"analysis_id": resolved_aid}).to_list(length=100)
    pred_map = {p["component_id"]: p for p in preds}

    results: list[RecoveryRecommendationRead] = []
    for comp in comps:
        pred = pred_map.get(comp["_id"])
        disp = pred.get("disposition", "REFURBISH") if pred else "REFURBISH"
        score = float(pred.get("reusability_score", 60.0)) if pred else 60.0
        est_val = float(pred.get("estimated_value_usd", 0.0)) if pred else 0.0

        cond = payload.physical_condition or (
            "Good / Intact"
            if score >= 80
            else "Minor Wear / Fair"
            if score >= 60
            else "Moderate Wear / Repairable"
        )
        reus = payload.reusability_assessment or (
            "Potentially Reusable"
            if disp == "DIRECT_REUSE"
            else "Potentially Repairable"
            if disp == "REFURBISH"
            else "Suitable for Material Recovery"
        )
        rec = await generate_recovery_recommendation(
            db=db,
            owner_id=owner_oid,
            payload=RecommendationRequest(
                analysis_id=str(resolved_aid),
                component_id=str(comp["_id"]),
                component_name=comp["label"],
                component_category=comp["category"],
                physical_condition=cond,
                functional_test_status=payload.functional_test_status,
                reusability_assessment=reus,
                estimated_recovery_value_usd=payload.estimated_recovery_value_usd or est_val,
                damage_indicator_count=payload.damage_indicator_count,
                severe_damage_present=payload.severe_damage_present,
                preferred_algorithm=payload.preferred_algorithm,
                persist=payload.persist,
            ),
        )
        results.append(rec)
    return results


@router.get("/recommendations/{analysis_id}", response_model=RecommendationHistoryResponse)
async def unified_get_analysis_recommendations(
    analysis_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> RecommendationHistoryResponse:
    a_oid = cols.parse_object_id(analysis_id, field_name="analysis_id")
    analysis = await db[cols.ANALYSES].find_one(
        {"$or": [{"_id": a_oid}, {"image_id": a_oid}], "owner_id": current_user["_id"]}
    )
    resolved_id = str(analysis["_id"]) if analysis else analysis_id
    items = await list_user_recommendations(db=db, owner_id=current_user["_id"], analysis_id=resolved_id)
    return RecommendationHistoryResponse(
        total_recommendations=len(items),
        pathway_distribution=summarize_pathway_distribution(items),
        items=items,
    )


# ---------------------------------------------------------------------------
# Recovery History (Paginated, Searchable, Filtered)
# ---------------------------------------------------------------------------
@router.get("/analysis-history", response_model=PaginatedAnalysisHistoryResponse)
async def unified_list_analysis_history(
    search: str | None = None,
    status_filter: str | None = None,
    disposition_filter: str | None = None,
    category: str | None = None,
    sort_by: str = "date",
    sort_order: str = "desc",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(require_roles("customer", "administrator")),
) -> PaginatedAnalysisHistoryResponse:
    return await list_analysis_history(
        db=db,
        viewer=current_user,
        search=search,
        status_filter=status_filter,
        disposition_filter=disposition_filter,
        category=category,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )


@router.get("/analysis-history/{analysis_id}")
async def unified_get_analysis_history_detail(
    analysis_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(require_roles("customer", "administrator")),
) -> dict[str, Any]:
    detail, _ = await get_analysis_history_detail(db=db, analysis_id=analysis_id, viewer=current_user)
    return {key: value for key, value in detail.items() if key != "image_path"}


@router.get("/analysis-history/{analysis_id}/image")
async def unified_get_analysis_history_image(
    analysis_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(require_roles("customer", "administrator")),
) -> FileResponse:
    image_path, mime_type = await get_analysis_history_image_path(
        db=db,
        analysis_id=analysis_id,
        viewer=current_user,
    )
    return FileResponse(path=str(image_path), media_type=mime_type)


@router.get("/analysis-history/{analysis_id}/report.pdf")
async def unified_download_analysis_report(
    analysis_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(require_roles("customer", "administrator")),
) -> Response:
    from app.services.pdf_report_service import generate_analysis_report_pdf

    detail, _ = await get_analysis_history_detail(db=db, analysis_id=analysis_id, viewer=current_user)
    pdf_content = await run_in_threadpool(generate_analysis_report_pdf, detail)
    short_id = detail["analysis"]["analysis_id"][-8:].upper()
    return Response(
        content=pdf_content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="rematrix-analysis-{short_id}.pdf"'},
    )


@router.get("/history", response_model=PaginatedHistoryResponse)
async def unified_list_history(
    search: str | None = None,
    action_type: str | None = None,
    category: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> PaginatedHistoryResponse:
    return await list_recovery_history(
        db=db,
        owner_id=current_user["_id"],
        search=search,
        action_type=action_type,
        category=category,
        page=page,
        page_size=page_size,
    )


@router.get("/history/{analysis_id}", response_model=CustomerAnalysisDetailResponse)
async def unified_get_history_detail(
    analysis_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> CustomerAnalysisDetailResponse:
    return await get_history_analysis_detail(
        db=db,
        analysis_id=analysis_id,
        owner_id=current_user["_id"],
    )
