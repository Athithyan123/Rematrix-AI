import math
from typing import Any
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.db import collections as cols
from app.schemas.customer import CustomerAnalysisDetailResponse
from app.schemas.history import HistoryEntryRead, PaginatedHistoryResponse
from app.services.customer_service import get_customer_analysis_detail


async def list_recovery_history(
    db: AsyncDatabase,
    *,
    owner_id: ObjectId,
    search: str | None = None,
    action_type: str | None = None,
    category: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> PaginatedHistoryResponse:
    query: dict[str, Any] = {"owner_id": owner_id}
    if action_type and action_type.strip():
        query["action_type"] = action_type.strip().upper()
    if category and category.strip():
        query["category"] = category.strip()
    if search and search.strip():
        pattern = {"$regex": search.strip(), "$options": "i"}
        query["$or"] = [
            {"title": pattern},
            {"device_name": pattern},
            {"category": pattern},
            {"status": pattern},
        ]

    total = await db[cols.RECOVERY_HISTORY].count_documents(query)
    limit = min(max(1, page_size), 100)
    skip = max(0, (page - 1) * limit)

    rows = await (
        db[cols.RECOVERY_HISTORY]
        .find(query)
        .sort("created_at", DESCENDING)
        .skip(skip)
        .limit(limit)
        .to_list(length=limit)
    )
    total_pages = max(1, math.ceil(total / limit)) if total > 0 else 1
    items = [HistoryEntryRead.model_validate(cols.serialize_doc(r)) for r in rows]
    return PaginatedHistoryResponse(
        total=total,
        page=page,
        page_size=limit,
        total_pages=total_pages,
        items=items,
    )


async def get_history_analysis_detail(
    db: AsyncDatabase,
    *,
    analysis_id: str,
    owner_id: ObjectId,
) -> CustomerAnalysisDetailResponse:
    return await get_customer_analysis_detail(db=db, scan_or_analysis_id=analysis_id, customer_id=owner_id)
