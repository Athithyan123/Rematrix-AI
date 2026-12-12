from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_active_user
from app.db.mongodb import get_db
from app.schemas.analytics import AnalyticsOverviewResponse
from app.services.recovery_service import build_analytics_overview

router = APIRouter()


@router.get("/overview", response_model=AnalyticsOverviewResponse)
async def analytics_overview(
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> AnalyticsOverviewResponse:
    overview = await build_analytics_overview(db=db, owner_id=current_user["_id"])
    return AnalyticsOverviewResponse(**overview)
