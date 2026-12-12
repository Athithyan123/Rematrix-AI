from contextlib import asynccontextmanager
import logging
from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.unified_endpoints import router as unified_router
from app.api.v1.endpoints import (
    analytics,
    assessments,
    auth,
    customer,
    health,
    portal,
    recommendations,
    recovery,
    recyclers,
    scans,
    valuation,
)
from app.api.v1.router import api_router as v1_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.db.init_db import init_database
from app.db.mongodb import check_database_health, close_mongo_connection, connect_to_mongo

configure_logging(debug=settings.DEBUG)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Startup & shutdown lifecycle checks for storage, MongoDB, indexes, and AI modules."""
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    settings.AUTH_DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)
    settings.ASSESSMENT_DIR.mkdir(parents=True, exist_ok=True)

    await connect_to_mongo()
    await init_database()
    db_ok, db_detail = await check_database_health()
    if db_ok:
        logger.info("MongoDB connectivity verified (%s).", db_detail)
    else:
        logger.warning("MongoDB not yet reachable on startup (%s). API remains up for diagnostics.", db_detail)
    try:
        yield
    finally:
        await close_mongo_connection()
        logger.info("Shutting down %s cleanly.", settings.APP_NAME)


def _build_api_router() -> APIRouter:
    """Assemble all REST endpoints cleanly under `/api` without route conflicts."""
    root_api = APIRouter()
    root_api.include_router(health.router, tags=["Health"])
    root_api.include_router(auth.router, prefix="/auth", tags=["Authentication"])
    root_api.include_router(portal.router, prefix="/portal", tags=["Role Portals & Verification"])
    root_api.include_router(customer.router, prefix="/customer", tags=["Customer Dashboard & Operations"])
    root_api.include_router(scans.router, prefix="/scans", tags=["PCB Scans"])
    root_api.include_router(assessments.router, prefix="/assessments", tags=["Condition & Reusability Assessment"])
    root_api.include_router(valuation.router, prefix="/valuation", tags=["Recovery Value Estimation"])
    root_api.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
    # Include literal recovery plan routes & recommendation metadata/predict/history routes before dynamic IDs
    root_api.include_router(recovery.router, prefix="/recovery", tags=["Recovery Optimization"])
    rec_literal = APIRouter()
    rec_literal.add_api_route("/metadata", recommendations.get_recommendation_metadata, methods=["GET"])
    rec_literal.add_api_route("/predict", recommendations.predict_recovery_recommendation, methods=["POST"], status_code=201)
    rec_literal.add_api_route("/history", recommendations.get_recommendation_history, methods=["GET"])
    rec_literal.add_api_route("/item/{recommendation_id}", recommendations.get_recommendation_detail, methods=["GET"])
    rec_literal.add_api_route("/{recommendation_id}", recommendations.delete_recommendation, methods=["DELETE"])
    root_api.include_router(rec_literal, prefix="/recommendations", tags=["Explainable AI Recommendations"])
    root_api.include_router(recyclers.router, prefix="/recyclers", tags=["Recycler Directory & Matching"])
    root_api.include_router(unified_router, tags=["Integrated Resource Endpoints"])
    return root_api


def create_application() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "REST API for ReMatriX AI: Electronic Component Identification, "
            "Reusability Assessment, Recovery Value Estimation, Explainable AI, and MongoDB Integration."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Mount both `/api/...` (unified REST endpoints) and `/api/v1/...` (versioned routes)
    app.include_router(v1_router, prefix=settings.API_V1_PREFIX)
    app.include_router(_build_api_router(), prefix=settings.API_PREFIX)

    @app.get("/", tags=["Root"])
    async def root() -> dict[str, str]:
        return {
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "database": "MongoDB (PyMongo Async)",
            "docs": "/docs",
            "health": f"{settings.API_PREFIX}/health",
        }

    return app


app = create_application()
