from datetime import datetime
from typing import Any
from pydantic import BaseModel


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


class PaginatedRecyclerResponse(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int
    items: list[dict[str, Any]]
