from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class RecoveryOptimizeRequest(BaseModel):
    strategy: str = Field(default="MAX_VALUE_PER_MINUTE")
    max_extraction_minutes: float | None = Field(default=None, gt=0)
    min_reusability_score: float = Field(default=50.0, ge=0.0, le=100.0)


class RecoveryPlanRead(BaseModel):
    id: str
    scan_id: str | None = None
    analysis_id: str | None = None
    strategy: str
    total_estimated_value_usd: float
    total_estimated_minutes: float
    sequence: list[dict[str, Any]]
    created_at: datetime
