from fastapi import APIRouter

from app.core.config import settings
from app.db.mongodb import check_database_health
from app.schemas.common import HealthResponse
from app.services.ai_service import get_ai_service

router = APIRouter()


@router.get("/health", response_model=HealthResponse, summary="System and MongoDB health check")
async def health_check() -> HealthResponse:
    db_ok, db_detail = await check_database_health()
    ai_service = get_ai_service()

    return HealthResponse(
        status="healthy" if db_ok else "degraded",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        database_connected=db_ok,
        database_detail=db_detail,
        ai_engine_mode=ai_service.mode,
    )
