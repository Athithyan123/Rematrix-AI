from fastapi import APIRouter, Depends, status
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import require_roles
from app.db import collections as cols
from app.db.mongodb import get_db
from app.schemas.customer import (
    CollectionRequestCreate,
    CollectionRequestRead,
    CustomerAnalysisDetailResponse,
    CustomerComponentItem,
    CustomerDashboardResponse,
    CustomerRecentAnalysisItem,
    NotificationRead,
    VerifiedRecyclerDirectoryItem,
)
from app.services.customer_service import (
    build_customer_dashboard,
    cancel_collection_request,
    create_collection_request,
    get_customer_analysis_detail,
    list_customer_analyses,
    list_customer_collections,
    list_customer_components,
    list_customer_notifications,
    list_verified_recyclers,
    mark_notification_read,
)

router = APIRouter()


@router.get("/dashboard", response_model=CustomerDashboardResponse)
async def customer_dashboard(
    current_user: dict = Depends(require_roles("customer")),
    db: AsyncDatabase = Depends(get_db),
) -> CustomerDashboardResponse:
    """Return customer-scoped KPIs, Recharts datasets, activity, pickups, notifications, and profile."""
    return await build_customer_dashboard(db=db, customer=current_user)


@router.get("/analyses", response_model=list[CustomerRecentAnalysisItem])
async def get_analysis_history(
    current_user: dict = Depends(require_roles("customer")),
    db: AsyncDatabase = Depends(get_db),
) -> list[CustomerRecentAnalysisItem]:
    """List all PCB analyses belonging exclusively to the authenticated customer."""
    return await list_customer_analyses(db=db, customer_id=current_user["_id"])


@router.get("/analyses/{scan_id}", response_model=CustomerAnalysisDetailResponse)
async def get_analysis_detail(
    scan_id: str,
    current_user: dict = Depends(require_roles("customer")),
    db: AsyncDatabase = Depends(get_db),
) -> CustomerAnalysisDetailResponse:
    """Retrieve component breakdown, XAI rationale, and recovery plan for one customer scan."""
    return await get_customer_analysis_detail(
        db=db,
        scan_or_analysis_id=scan_id,
        customer_id=current_user["_id"],
    )


@router.get("/components", response_model=list[CustomerComponentItem])
async def get_customer_components(
    current_user: dict = Depends(require_roles("customer")),
    db: AsyncDatabase = Depends(get_db),
) -> list[CustomerComponentItem]:
    """List all identified components and reusability predictions for the current customer."""
    return await list_customer_components(db=db, customer_id=current_user["_id"])


@router.get("/collections", response_model=list[CollectionRequestRead])
async def get_customer_collections(
    current_user: dict = Depends(require_roles("customer")),
    db: AsyncDatabase = Depends(get_db),
) -> list[CollectionRequestRead]:
    rows = await list_customer_collections(db=db, customer_id=current_user["_id"])
    return [CollectionRequestRead.model_validate(cols.serialize_doc(item)) for item in rows]


@router.post("/collections", response_model=CollectionRequestRead, status_code=status.HTTP_201_CREATED)
async def submit_collection_request(
    payload: CollectionRequestCreate,
    current_user: dict = Depends(require_roles("customer")),
    db: AsyncDatabase = Depends(get_db),
) -> CollectionRequestRead:
    created = await create_collection_request(db=db, customer=current_user, payload=payload)
    return CollectionRequestRead.model_validate(cols.serialize_doc(created))


@router.patch("/collections/{request_id}/cancel", response_model=CollectionRequestRead)
async def cancel_customer_collection(
    request_id: str,
    current_user: dict = Depends(require_roles("customer")),
    db: AsyncDatabase = Depends(get_db),
) -> CollectionRequestRead:
    updated = await cancel_collection_request(
        db=db,
        request_id=request_id,
        customer_id=current_user["_id"],
    )
    return CollectionRequestRead.model_validate(cols.serialize_doc(updated))


@router.get("/recyclers", response_model=list[VerifiedRecyclerDirectoryItem])
async def get_verified_recycler_directory(
    search: str | None = None,
    location: str | None = None,
    category: str | None = None,
    component_category: str | None = None,
    service_type: str | None = None,
    _: dict = Depends(require_roles("customer")),
    db: AsyncDatabase = Depends(get_db),
) -> list[VerifiedRecyclerDirectoryItem]:
    """Return verified recycling organizations from MongoDB for customer matching."""
    items, _ = await list_verified_recyclers(
        db=db,
        search=search,
        location=location,
        category=category,
        component_category=component_category,
        service_type=service_type,
        verified_only=True,
    )
    return items


@router.get("/notifications", response_model=list[NotificationRead])
async def get_notifications(
    current_user: dict = Depends(require_roles("customer")),
    db: AsyncDatabase = Depends(get_db),
) -> list[NotificationRead]:
    rows = await list_customer_notifications(db=db, customer_id=current_user["_id"])
    return [NotificationRead.model_validate(cols.serialize_doc(n)) for n in rows]


@router.patch("/notifications/{notification_id}/read", response_model=NotificationRead)
async def mark_customer_notification_read(
    notification_id: str,
    current_user: dict = Depends(require_roles("customer")),
    db: AsyncDatabase = Depends(get_db),
) -> NotificationRead:
    item = await mark_notification_read(
        db=db,
        notification_id=notification_id,
        customer_id=current_user["_id"],
    )
    return NotificationRead.model_validate(cols.serialize_doc(item))
