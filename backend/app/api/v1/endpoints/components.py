from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_active_user
from app.db import collections as cols
from app.db.mongodb import get_db
from app.schemas.component import ComponentRead, ExplainabilityResponse

router = APIRouter()


@router.get("/components", response_model=list[ComponentRead])
async def list_components(
    scan_id: str | None = None,
    analysis_id: str | None = None,
    limit: int = 50,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> list[ComponentRead]:
    """List detected electronic components in MongoDB for scans owned by the current user."""
    query: dict = {"owner_id": current_user["_id"]}
    target_id = analysis_id or scan_id
    if target_id:
        oid = cols.parse_object_id(target_id, field_name="analysis_id")
        query["$or"] = [{"analysis_id": oid}, {"image_id": oid}]

    cap = min(max(1, limit), 200)
    rows = await (
        db[cols.DETECTED_COMPONENTS].find(query).sort("created_at", DESCENDING).limit(cap).to_list(length=cap)
    )
    result: list[ComponentRead] = []
    for row in rows:
        data = cols.serialize_doc(row) or {}
        data["scan_id"] = data.get("image_id") or data.get("analysis_id")
        result.append(ComponentRead.model_validate(data))
    return result


@router.get("/components/{component_id}", response_model=ComponentRead)
async def get_component(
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


@router.get("/assessments/{assessment_id}/explain", response_model=ExplainabilityResponse)
async def explain_assessment(
    assessment_id: str,
    method: str = Query(default="shap", pattern="^(shap|lime)$"),
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ExplainabilityResponse:
    """Return SHAP or LIME feature attributions explaining a component's reusability grade."""
    oid = cols.parse_object_id(assessment_id, field_name="assessment_id")
    prediction = await db[cols.REUSABILITY_PREDICTIONS].find_one(
        {"$or": [{"_id": oid}, {"component_id": oid}], "owner_id": current_user["_id"]},
        sort=[("created_at", DESCENDING)],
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
