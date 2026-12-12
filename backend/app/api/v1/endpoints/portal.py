from collections import Counter
from fastapi import APIRouter, Depends
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import require_roles, require_verified_account
from app.db import collections as cols
from app.db.mongodb import get_db
from app.schemas.auth import AdminVerificationDecisionRequest
from app.schemas.customer import VerifiedRecyclerDirectoryItem
from app.schemas.recycler import (
    AdminRecyclerUpdateRequest,
    DeliveryRequestRead,
    DeliveryStatusUpdate,
    DemoSeedResponse,
)
from app.schemas.user import UserRead
from app.services.auth_service import admin_review_user_verification, serialize_user_for_read
from app.services.recycler_service import (
    admin_list_all_recyclers,
    admin_seed_demo_recyclers,
    admin_update_recycler,
    list_delivery_requests,
    update_delivery_status,
)

router = APIRouter()


@router.get("/customer/overview")
async def customer_portal_overview(
    current_user: dict = Depends(require_roles("customer")),
) -> dict:
    """Protected Customer workspace summary."""
    return {
        "role": current_user["role"],
        "verification_status": current_user["verification_status"],
        "welcome_message": f"Welcome back, {current_user['full_name']}",
        "capabilities": [
            "Submit retired electronics and PCB scan requests",
            "Track collection pickups and recovery value estimates",
            "Review sustainability and reuse impact reports",
        ],
    }


@router.get("/agent/dashboard")
async def agent_operational_dashboard(
    _: dict = Depends(require_roles("collecting_agent")),
    verified_user: dict = Depends(require_verified_account),
) -> dict:
    """Operational dashboard strictly restricted to VERIFIED Collecting Agents."""
    profile = verified_user.get("agent_profile") or {}
    return {
        "role": verified_user["role"],
        "verification_status": verified_user["verification_status"],
        "service_area": profile.get("service_area"),
        "address": profile.get("address"),
        "assigned_pickups": [],
        "status": "operational_ready",
    }


@router.get("/recycler/dashboard")
async def recycler_operational_dashboard(
    _: dict = Depends(require_roles("recycler")),
    verified_user: dict = Depends(require_verified_account),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    """Operational dashboard strictly restricted to VERIFIED Recyclers with live matched deliveries."""
    profile = verified_user.get("recycler_profile") or {}
    rec_doc = await db[cols.RECYCLERS].find_one({"user_id": verified_user["_id"]})
    deliveries = await list_delivery_requests(db=db, current_user=verified_user, limit=100)
    status_counts = dict(Counter(d.status for d in deliveries))

    return {
        "role": verified_user["role"],
        "verification_status": verified_user["verification_status"],
        "recycler_id": str(rec_doc["_id"]) if rec_doc else str(verified_user["_id"]),
        "organization_name": (rec_doc or {}).get("organization_name") or profile.get("organization_name"),
        "contact_person": (rec_doc or {}).get("contact_person") or profile.get("contact_person"),
        "address": (rec_doc or {}).get("address") or profile.get("address"),
        "service_location": (rec_doc or {}).get("service_location") or profile.get("service_location", ""),
        "accepted_categories": (rec_doc or {}).get("accepted_categories") or profile.get("accepted_categories", []),
        "accepted_component_categories": (rec_doc or {}).get("accepted_component_categories")
        or profile.get("accepted_component_categories", []),
        "recycling_services": (rec_doc or {}).get("recycling_services") or profile.get("recycling_services", []),
        "delivery_requests": [d.model_dump() for d in deliveries],
        "matched_batches": [d.model_dump() for d in deliveries],
        "status_summary": status_counts,
        "status": "operational_ready",
    }


@router.get("/admin/overview")
async def admin_overview(
    current_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    """Administrator platform governance overview backed by MongoDB counts."""
    total_users = await db[cols.USERS].count_documents({})
    pending_verifications = await db[cols.USERS].count_documents({"verification_status": "PENDING_VERIFICATION"})
    verified_agents = await db[cols.USERS].count_documents(
        {"role": "collecting_agent", "verification_status": "VERIFIED"}
    )
    verified_recyclers = await db[cols.RECYCLERS].count_documents(
        {"verification_status": "VERIFIED", "is_active": True}
    )
    total_recyclers = await db[cols.RECYCLERS].count_documents({})
    total_deliveries = await db[cols.DELIVERY_REQUESTS].count_documents({})
    active_deliveries = await db[cols.DELIVERY_REQUESTS].count_documents(
        {"status": {"$in": ["PENDING", "MATCHED", "ACCEPTED", "IN_TRANSIT", "RECEIVED", "PROCESSING"]}}
    )
    return {
        "admin_email": current_user["email"],
        "total_users": total_users,
        "pending_verifications": pending_verifications,
        "verified_agents": verified_agents,
        "verified_recyclers": verified_recyclers,
        "total_recyclers": total_recyclers,
        "total_deliveries": total_deliveries,
        "active_deliveries": active_deliveries,
    }


@router.get("/admin/pending-verifications", response_model=list[UserRead])
async def list_pending_verifications(
    _: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_db),
) -> list[UserRead]:
    """List Collecting Agent and Recycler accounts awaiting verification review."""
    users = await (
        db[cols.USERS]
        .find({"role": {"$in": ["collecting_agent", "recycler"]}})
        .sort("created_at", DESCENDING)
        .to_list(length=500)
    )
    return [serialize_user_for_read(u) for u in users]


@router.patch("/admin/users/{user_id}/verify", response_model=UserRead)
async def review_user_verification(
    user_id: str,
    decision: AdminVerificationDecisionRequest,
    admin_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_db),
) -> UserRead:
    """Approve or reject a Collecting Agent or Recycler account."""
    updated = await admin_review_user_verification(
        db=db,
        admin_user=admin_user,
        target_user_id=user_id,
        decision=decision,
    )
    return serialize_user_for_read(updated)


@router.get("/admin/recyclers", response_model=list[VerifiedRecyclerDirectoryItem])
async def admin_list_recyclers_endpoint(
    verification_status: str | None = None,
    search: str | None = None,
    _: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_db),
) -> list[VerifiedRecyclerDirectoryItem]:
    """List all recycling organizations in MongoDB across all verification/active states."""
    return await admin_list_all_recyclers(
        db=db,
        verification_status=verification_status,
        search=search,
    )


@router.patch("/admin/recyclers/{recycler_id}", response_model=VerifiedRecyclerDirectoryItem)
async def admin_update_recycler_endpoint(
    recycler_id: str,
    payload: AdminRecyclerUpdateRequest,
    admin_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_db),
) -> VerifiedRecyclerDirectoryItem:
    """Admin management endpoint to edit recycler capabilities, services, location, or verification status."""
    return await admin_update_recycler(
        db=db,
        admin_user=admin_user,
        recycler_id=recycler_id,
        payload=payload,
    )


@router.post("/admin/recyclers/demo-seed", response_model=DemoSeedResponse)
async def admin_seed_demo_recyclers_endpoint(
    admin_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_db),
) -> DemoSeedResponse:
    """Seed clearly labeled sample demonstration recyclers for development environments."""
    return await admin_seed_demo_recyclers(db=db, admin_user=admin_user)


@router.get("/admin/deliveries", response_model=list[DeliveryRequestRead])
async def admin_list_deliveries_endpoint(
    status_filter: str | None = None,
    recycler_id: str | None = None,
    admin_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_db),
) -> list[DeliveryRequestRead]:
    """List all recycling delivery requests across the platform for status monitoring."""
    return await list_delivery_requests(
        db=db,
        current_user=admin_user,
        status_filter=status_filter,
        recycler_id=recycler_id,
        limit=200,
    )


@router.patch("/admin/deliveries/{delivery_id}", response_model=DeliveryRequestRead)
async def admin_update_delivery_endpoint(
    delivery_id: str,
    payload: DeliveryStatusUpdate,
    admin_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_db),
) -> DeliveryRequestRead:
    """Admin endpoint to update delivery status or reassign a matched verified recycler."""
    return await update_delivery_status(
        db=db,
        current_user=admin_user,
        delivery_id=delivery_id,
        payload=payload,
    )
