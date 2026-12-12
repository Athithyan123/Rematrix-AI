from typing import Any
from pydantic import BaseModel


class AnalyticsSummary(BaseModel):
    total_scans: int
    detected_components: int
    avg_reusability_score: float
    estimated_salvage_usd: float


class AnalyticsOverviewResponse(BaseModel):
    summary: AnalyticsSummary
    disposition_by_category: list[dict[str, Any]]
    value_trend: list[dict[str, Any]]
    recent_components: list[dict[str, Any]]
