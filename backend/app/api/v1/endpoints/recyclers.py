import math
from fastapi import APIRouter, Depends, Query, status
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_active_user, require_roles
from app.db.mongodb import get_db
from app.schemas.customer import VerifiedRecyclerDirectoryItem
from app.schemas.history import PaginatedRecyclerResponse
from app.schemas.recycler import (
    AdminRecyclerUpdateRequest,
    DeliveryRequestCreate,
    DeliveryRequestRead,
    DeliveryStatusUpdate,
    DemoSeedResponse,
    RecyclerMatchRequest,
    RecyclerMatchResponse,
    RecyclerMetadataResponse,
)
from app.services.recycler_service import (
    admin_seed_demo_recyclers,
    admin_update_recycler,
    build_recycler_metadata,
    create_delivery_request,
    get_recycler_detail,
    list_delivery_requests,
    list_verified_recyclers,
    match_recyclers,
    update_delivery_status,
)

router = APIRouter()


@router.get("/metadata", response_model=RecyclerMetadataResponse)
async def recycler_metadata(db: AsyncDatabase = Depends(get_db)) -> RecyclerMetadataResponse:
    """Return supported e-waste types, component categories, recycling services, and matching options."""
    return RecyclerMetadataResponse(**await build_recycler_metadata(db))


@router.post("/match", response_model=RecyclerMatchResponse)
async def match_recyclers_endpoint(
    payload: RecyclerMatchRequest,
    current_user: dict = Depends(get_current_active_user),
    db: AsyncDatabase = Depends(get_db),
) -> RecyclerMatchResponse:
    """Match e-waste categories, detected scan components, service location & recovery goals to verified recyclers."""
    return await match_recyclers(db=db, owner_id=current_user["_id"], payload=payload)


@router.get("/deliveries", response_model=list[DeliveryRequestRead])
async def get_delivery_requests_endpoint(
    status_filter: str | None = None,
    recycler_id: str | None = None,
    limit: int = Query(default=100, ge=1, le=300),
    current_user: dict = Depends(get_current_active_user),
    db: AsyncDatabase = Depends(get_db),
) -> list[DeliveryRequestRead]:
    """List delivery/intake requests scoped by caller role (customer, verified recycler, or admin)."""
    return await list_delivery_requests(
        db=db,
        current_user=current_user,
        status_filter=status_filter,
        recycler_id=recycler_id,
        limit=limit,
    )


@router.post("/deliveries", response_model=DeliveryRequestRead, status_code=status.HTTP_201_CREATED)
async def create_delivery_request_endpoint(
    payload: DeliveryRequestCreate,
    current_user: dict = Depends(require_roles("customer", "administrator")),
    db: AsyncDatabase = Depends(get_db),
) -> DeliveryRequestRead:
    """Create a matched e-waste delivery request routed to an active verified recycler."""
    return await create_delivery_request(db=db, creator_user=current_user, payload=payload)


@router.patch("/deliveries/{delivery_id}/status", response_model=DeliveryRequestRead)
async def update_delivery_status_endpoint(
    delivery_id: str,
    payload: DeliveryStatusUpdate,
    current_user: dict = Depends(get_current_active_user),
    db: AsyncDatabase = Depends(get_db),
) -> DeliveryRequestRead:
    """Update recycling delivery status (Recycler updates intake/processing; Admin manages/reassigns; Customer cancels pending)."""
    return await update_delivery_status(
        db=db,
        current_user=current_user,
        delivery_id=delivery_id,
        payload=payload,
    )


@router.post("/demo-seed", response_model=DemoSeedResponse)
async def seed_demo_recyclers_endpoint(
    admin_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_db),
) -> DemoSeedResponse:
    """Insert clearly marked placeholder sample recyclers for development demonstration."""
    return await admin_seed_demo_recyclers(db=db, admin_user=admin_user)


@router.patch("/admin/{recycler_id}", response_model=VerifiedRecyclerDirectoryItem)
async def admin_edit_recycler_endpoint(
    recycler_id: str,
    payload: AdminRecyclerUpdateRequest,
    admin_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_db),
) -> VerifiedRecyclerDirectoryItem:
    """Administrator endpoint to manage recycler metadata, services, capabilities, or verification state."""
    return await admin_update_recycler(
        db=db,
        admin_user=admin_user,
        recycler_id=recycler_id,
        payload=payload,
    )


@router.get("", response_model=PaginatedRecyclerResponse)
async def list_recyclers_endpoint(
    search: str | None = None,
    location: str | None = None,
    category: str | None = None,
    component_category: str | None = None,
    service_type: str | None = None,
    verified_only: bool = True,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: dict = Depends(get_current_active_user),
    db: AsyncDatabase = Depends(get_db),
) -> PaginatedRecyclerResponse:
    """Search and filter recyclers across location, component category, accepted e-waste type & service type."""
    items, total = await list_verified_recyclers(
        db=db,
        search=search,
        location=location,
        category=category,
        component_category=component_category,
        service_type=service_type,
        verified_only=verified_only,
        page=page,
        page_size=page_size,
    )
    return PaginatedRecyclerResponse(
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)) if total else 1,
        items=[item.model_dump() for item in items],
    )


@router.get("/{recycler_id}", response_model=VerifiedRecyclerDirectoryItem)
async def get_recycler_detail_endpoint(
    recycler_id: str,
    _: dict = Depends(get_current_active_user),
    db: AsyncDatabase = Depends(get_db),
) -> VerifiedRecyclerDirectoryItem:
    return await get_recycler_detail(db=db, recycler_id=recycler_id)
