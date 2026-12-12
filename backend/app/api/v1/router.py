from fastapi import APIRouter

from app.api.v1.endpoints import analytics, assessments, auth, components, customer, health, portal, recommendations, recovery, recyclers, scans, valuation

api_router = APIRouter()

api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(portal.router, prefix="/portal", tags=["Role Portals & Verification"])
api_router.include_router(customer.router, prefix="/customer", tags=["Customer Dashboard & Operations"])
api_router.include_router(scans.router, prefix="/scans", tags=["PCB Scans"])
api_router.include_router(assessments.router, prefix="/assessments", tags=["Condition & Reusability Assessment"])
api_router.include_router(components.router, tags=["Components & Explainability"])
api_router.include_router(recovery.router, prefix="/recovery", tags=["Recovery Optimization"])
api_router.include_router(recyclers.router, prefix="/recyclers", tags=["Recycler Directory & Matching"])
api_router.include_router(valuation.router, prefix="/valuation", tags=["Recovery Value Estimation"])
api_router.include_router(recommendations.router, prefix="/recommendations", tags=["Explainable AI Recommendations"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
