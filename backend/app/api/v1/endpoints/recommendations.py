from fastapi import APIRouter, Depends, status
from pymongo.asynchronous.database import AsyncDatabase

from ai_engine.config import COMPONENT_CLASSES
from ai_engine.recommendations import CONDITION_INTEGRITY_MAP, RECOVERY_CATEGORIES
from ai_engine.valuation import FUNCTIONAL_VERIFICATION_PROFILES
from app.api.deps import get_current_active_user
from app.db.mongodb import get_db
from app.schemas.common import MessageResponse
from app.schemas.recommendation import (
    RecommendationHistoryResponse,
    RecommendationMetadataResponse,
    RecommendationOption,
    RecommendationRequest,
    RecoveryRecommendationRead,
)
from app.services.ai_service import get_ai_service
from app.services.recommendation_service import (
    delete_owned_recommendation,
    generate_recovery_recommendation,
    get_owned_recommendation,
    list_user_recommendations,
    summarize_pathway_distribution,
)

router = APIRouter()

REUSABILITY_INPUT_OPTIONS = [
    "Potentially Reusable",
    "Requires Inspection",
    "Potentially Repairable",
    "Suitable for Material Recovery",
]


@router.get("/metadata", response_model=RecommendationMetadataResponse)
def get_recommendation_metadata() -> RecommendationMetadataResponse:
    """Return recommendation options, trained ML status, and transparent prototype disclosure."""
    model_info = get_ai_service().get_recommendation_model_status()
    return RecommendationMetadataResponse(
        is_trained_model=model_info["is_trained_model"],
        active_algorithm=model_info["active_algorithm"],
        model_status=model_info["model_status"],
        prototype_disclosure=(
            "Random Forest and XGBoost model weights are integrated when trained and available. "
            "If no trained weights exist on disk, recommendations and SHAP/LIME explanations operate "
            "explicitly as a transparent rule-based prototype pending labelled model training."
        ),
        recovery_categories=list(RECOVERY_CATEGORIES),
        available_algorithms=model_info["available_algorithms"],
        component_categories=list(COMPONENT_CLASSES),
        physical_conditions=list(CONDITION_INTEGRITY_MAP.keys()),
        reusability_options=REUSABILITY_INPUT_OPTIONS,
        functional_test_statuses=[
            RecommendationOption(id=key, label=profile["label"])
            for key, profile in FUNCTIONAL_VERIFICATION_PROFILES.items()
        ],
    )


@router.post("/predict", response_model=RecoveryRecommendationRead, status_code=status.HTTP_201_CREATED)
async def predict_recovery_recommendation(
    payload: RecommendationRequest,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> RecoveryRecommendationRead:
    return await generate_recovery_recommendation(
        db=db,
        owner_id=current_user["_id"],
        payload=payload,
    )


@router.get("/history", response_model=RecommendationHistoryResponse)
async def get_recommendation_history(
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> RecommendationHistoryResponse:
    items = await list_user_recommendations(db=db, owner_id=current_user["_id"])
    return RecommendationHistoryResponse(
        total_recommendations=len(items),
        pathway_distribution=summarize_pathway_distribution(items),
        items=items,
    )


@router.get("/item/{recommendation_id}", response_model=RecoveryRecommendationRead)
@router.get("/{recommendation_id}", response_model=RecoveryRecommendationRead)
async def get_recommendation_detail(
    recommendation_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> RecoveryRecommendationRead:
    return await get_owned_recommendation(
        db=db,
        recommendation_or_analysis_id=recommendation_id,
        owner_id=current_user["_id"],
    )


@router.delete("/{recommendation_id}", response_model=MessageResponse)
async def delete_recommendation(
    recommendation_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> MessageResponse:
    await delete_owned_recommendation(
        db=db,
        recommendation_id=recommendation_id,
        owner_id=current_user["_id"],
    )
    return MessageResponse(message="Recovery recommendation deleted successfully.")
