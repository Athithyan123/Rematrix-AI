from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_active_user
from app.db.mongodb import get_db
from app.schemas.recovery import RecoveryOptimizeRequest, RecoveryPlanRead
from app.services.recovery_service import get_scan_recovery_plan, regenerate_recovery_plan

router = APIRouter()


@router.get("/plans/{scan_id}", response_model=RecoveryPlanRead)
async def get_recovery_plan(
    scan_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> RecoveryPlanRead:
    return await get_scan_recovery_plan(
        db=db,
        scan_or_analysis_id=scan_id,
        owner_id=current_user["_id"],
    )


@router.post("/plans/{scan_id}/optimize", response_model=RecoveryPlanRead)
async def optimize_recovery_plan(
    scan_id: str,
    payload: RecoveryOptimizeRequest,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> RecoveryPlanRead:
    return await regenerate_recovery_plan(
        db=db,
        scan_or_analysis_id=scan_id,
        owner_id=current_user["_id"],
        payload=payload,
    )
