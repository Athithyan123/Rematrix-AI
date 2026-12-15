from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class HistoryEntryRead(BaseModel):
    id: str
    owner_id: str
    analysis_id: str | None = None
    image_id: str | None = None
    action_type: str
    title: str
    device_name: str | None = None
    category: str | None = None
    status: str
    summary_metrics: dict[str, Any] = {}
    created_at: datetime


class PaginatedHistoryResponse(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int
    items: list[HistoryEntryRead]


class AnalysisHistoryItem(BaseModel):
    analysis_id: str
    image_id: str | None = None
    short_id: str
    device_name: str
    board_type: str
    component_count: int
    reusability_status: str
    reusability_disposition: str
    estimated_value_usd: float
    recommended_method: str
    date: datetime
    status: str
    collection_requests: list[dict[str, Any]] = Field(default_factory=list)
    delivery_requests: list[dict[str, Any]] = Field(default_factory=list)


class PaginatedAnalysisHistoryResponse(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int
    items: list[AnalysisHistoryItem]


class PaginatedRecyclerResponse(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int
    items: list[dict[str, Any]]
