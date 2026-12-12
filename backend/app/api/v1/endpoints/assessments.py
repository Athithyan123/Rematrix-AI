from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from fastapi.responses import FileResponse
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_active_user
from app.db.mongodb import get_db
from app.schemas.common import MessageResponse
from app.schemas.condition_assessment import (
    ConditionAssessmentHistoryResponse,
    ConditionAssessmentMetadataResponse,
    ConditionAssessmentRead,
)
from app.services.ai_service import get_ai_service
from app.services.assessment_service import (
    create_condition_assessment,
    delete_owned_assessment,
    get_owned_assessment,
    list_user_condition_assessments,
    parse_json_payload,
    resolve_assessment_image_path,
    serialize_assessment,
)

router = APIRouter()

DAMAGE_INDICATOR_CATALOG = [
    {"id": "burn_marks", "label": "Burn Marks / Charring"},
    {"id": "corrosion_oxidation", "label": "Corrosion / Oxidation"},
    {"id": "bent_missing_pins", "label": "Bent or Missing Pins"},
    {"id": "cracked_casing", "label": "Cracked / Chipped Package"},
    {"id": "swollen_capacitor", "label": "Swollen / Leaking Capacitor"},
    {"id": "solder_pad_damage", "label": "Damaged Solder Pads"},
    {"id": "pcb_delamination", "label": "Delamination / Blistering"},
    {"id": "physical_contamination", "label": "Flux / Dust Contamination"},
]

COMPONENT_CATEGORIES = [
    "RAM",
    "CPU",
    "Motherboard",
    "Capacitor",
    "Resistor",
    "Circuit board",
    "Power supply component",
    "Storage device",
    "Connector",
    "Electronic cable",
]

REUSABILITY_CATEGORIES = [
    "Potentially Reusable",
    "Requires Inspection",
    "Potentially Repairable",
    "Suitable for Material Recovery",
]


@router.get("/metadata", response_model=ConditionAssessmentMetadataResponse)
def get_assessment_metadata() -> ConditionAssessmentMetadataResponse:
    """Return assessment input options and real trained-model availability status."""
    is_trained, model_status = get_ai_service().get_assessment_model_status()
    return ConditionAssessmentMetadataResponse(
        is_trained_model=is_trained,
        model_status=model_status,
        disclaimer=(
            "A photograph cannot establish whether an electronic component is electrically functional. "
            "Visual condition assessment is reported separately from verified electrical/functional testing."
        ),
        component_categories=COMPONENT_CATEGORIES,
        damage_indicators=DAMAGE_INDICATOR_CATALOG,
        reusability_categories=REUSABILITY_CATEGORIES,
    )


@router.post("/predict", response_model=ConditionAssessmentRead, status_code=status.HTTP_201_CREATED)
async def predict_component_condition(
    component_name: str = Form(..., min_length=2, max_length=160),
    component_category: str = Form(..., min_length=2, max_length=80),
    visible_damage_indicators: str = Form(default="[]"),
    physical_inspection: str = Form(default="{}"),
    functional_test_info: str = Form(default="{}"),
    component_detection_id: str | None = Form(default=None),
    image: UploadFile | None = File(default=None),
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ConditionAssessmentRead:
    """Assess component condition & reuse potential from image, physical, and optional functional inputs."""
    indicators = parse_json_payload(visible_damage_indicators, [])
    physical = parse_json_payload(physical_inspection, {})
    functional = parse_json_payload(functional_test_info, {})

    record = await create_condition_assessment(
        db=db,
        owner=current_user,
        component_name=component_name,
        component_category=component_category,
        image=image,
        visible_damage_indicators=indicators,
        physical_inspection=physical,
        functional_test_info=functional,
        component_id=component_detection_id,
    )
    return serialize_assessment(record)


@router.get("/history", response_model=ConditionAssessmentHistoryResponse)
async def get_assessment_history(
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ConditionAssessmentHistoryResponse:
    """Return user-scoped condition assessment history and category distribution."""
    items, distribution = await list_user_condition_assessments(db=db, owner_id=current_user["_id"])
    return ConditionAssessmentHistoryResponse(
        total_assessments=len(items),
        distribution=distribution,
        items=[serialize_assessment(item) for item in items],
    )


@router.get("/{assessment_id}", response_model=ConditionAssessmentRead)
async def get_assessment_detail(
    assessment_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ConditionAssessmentRead:
    item = await get_owned_assessment(
        db=db,
        assessment_or_component_id=assessment_id,
        owner_id=current_user["_id"],
    )
    return serialize_assessment(item)


@router.get("/{assessment_id}/image")
async def get_assessment_image(
    assessment_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> FileResponse:
    """Stream stored component image strictly to the authenticated owner."""
    item = await get_owned_assessment(
        db=db,
        assessment_or_component_id=assessment_id,
        owner_id=current_user["_id"],
    )
    path = resolve_assessment_image_path(item)
    return FileResponse(path=str(path), filename=item.get("image_filename") or "component.png")


@router.delete("/{assessment_id}", response_model=MessageResponse)
async def delete_assessment(
    assessment_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> MessageResponse:
    await delete_owned_assessment(db=db, assessment_id=assessment_id, owner_id=current_user["_id"])
    return MessageResponse(message="Assessment deleted.")
