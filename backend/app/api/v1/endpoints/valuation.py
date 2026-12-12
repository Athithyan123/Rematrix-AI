from fastapi import APIRouter, Depends, status
from pymongo.asynchronous.database import AsyncDatabase

from ai_engine.config import COMPONENT_CLASSES
from ai_engine.valuation import (
    FUNCTIONAL_VERIFICATION_PROFILES,
    NON_GUARANTEE_DISCLAIMER,
    PHYSICAL_CONDITION_SCORES,
    REUSABILITY_PROFILES,
)
from app.api.deps import get_current_active_user
from app.db.mongodb import get_db
from app.schemas.common import MessageResponse
from app.schemas.valuation import (
    FunctionalOption,
    PriceReferenceRead,
    ValuationBatchRequest,
    ValuationBatchResponse,
    ValuationHistoryResponse,
    ValuationMetadataResponse,
)
from app.services.ai_service import get_ai_service
from app.services.valuation_service import (
    delete_owned_valuation_estimate,
    list_price_references,
    list_user_valuation_history,
    run_recovery_value_estimation,
)

router = APIRouter()

CANONICAL_REUSABILITY_OPTIONS = [
    "Potentially Reusable",
    "Requires Inspection",
    "Potentially Repairable",
    "Suitable for Material Recovery",
]


@router.get("/metadata", response_model=ValuationMetadataResponse)
def get_valuation_metadata() -> ValuationMetadataResponse:
    """Return valuation dropdown options, regression model status, and non-guarantee disclosures."""
    is_trained, model_status = get_ai_service().get_valuation_model_status()
    return ValuationMetadataResponse(
        is_trained_regression_model=is_trained,
        model_status=model_status,
        non_guarantee_disclaimer=NON_GUARANTEE_DISCLAIMER,
        demonstration_data_notice=(
            "Reference unit prices stored in MongoDB `price_references` are documented, dated demonstration "
            "sample benchmarks (`is_demonstration_data=true`). Actual recovery proceeds vary with testing, "
            "regional demand, logistics, and buyer verification."
        ),
        component_categories=list(COMPONENT_CLASSES),
        physical_conditions=list(PHYSICAL_CONDITION_SCORES.keys()),
        reusability_options=[opt for opt in CANONICAL_REUSABILITY_OPTIONS if opt in REUSABILITY_PROFILES],
        functional_verification_statuses=[
            FunctionalOption(id=key, label=profile["label"])
            for key, profile in FUNCTIONAL_VERIFICATION_PROFILES.items()
        ],
    )


@router.get("/references", response_model=list[PriceReferenceRead])
async def get_price_references(
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),  # noqa: ARG001
) -> list[PriceReferenceRead]:
    """List documented and dated reference price records from MongoDB."""
    return await list_price_references(db)


@router.post("/estimate", response_model=ValuationBatchResponse, status_code=status.HTTP_201_CREATED)
async def estimate_recovery_value(
    payload: ValuationBatchRequest,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ValuationBatchResponse:
    """Estimate Reuse, Repair/Refurbishment, and Material Recovery values for submitted components."""
    return await run_recovery_value_estimation(db=db, owner_id=current_user["_id"], payload=payload)


@router.get("/history", response_model=ValuationHistoryResponse)
async def get_valuation_history(
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ValuationHistoryResponse:
    """Return saved recovery value estimates for the authenticated user."""
    estimates = await list_user_valuation_history(db=db, owner_id=current_user["_id"])
    return ValuationHistoryResponse(
        total_estimates=len(estimates),
        total_quantity=sum(item.quantity for item in estimates),
        cumulative_reuse_value_usd=round(sum(item.reuse_value_usd for item in estimates), 2),
        cumulative_repair_value_usd=round(sum(item.repair_value_usd for item in estimates), 2),
        cumulative_material_recovery_value_usd=round(
            sum(item.material_recovery_value_usd for item in estimates), 2
        ),
        cumulative_recommended_value_usd=round(sum(item.recommended_value_usd for item in estimates), 2),
        estimates=estimates,
    )


@router.delete("/history/{estimate_id}", response_model=MessageResponse)
async def delete_valuation_estimate(
    estimate_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> MessageResponse:
    await delete_owned_valuation_estimate(
        db=db,
        estimate_id=estimate_id,
        owner_id=current_user["_id"],
    )
    return MessageResponse(message="Recovery value estimate deleted successfully.")
