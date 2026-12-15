"""MongoDB-backed Recycler Directory, Multi-Factor Matching Engine, Delivery Workflow & Admin Governance."""

from datetime import datetime, timezone
import re
from typing import Any
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.db import collections as cols
from app.schemas.customer import VerifiedRecyclerDirectoryItem
from app.schemas.recycler import (
    AdminRecyclerUpdateRequest,
    DeliveryRequestCreate,
    DeliveryRequestRead,
    DeliveryStatusUpdate,
    DemoSeedResponse,
    MATERIAL_RECOVERY_REQUIREMENTS,
    RECYCLER_COMPONENT_CATEGORIES,
    RECYCLER_EWASTE_CATEGORIES,
    RECYCLING_SERVICES,
    RecyclerMatchRequest,
    RecyclerMatchResponse,
    RecyclerMatchResult,
    DELIVERY_STATUSES,
)

_EWASTE_TO_COMPONENTS_MAP: dict[str, list[str]] = {
    "pcb": ["Circuit board", "Capacitor", "Resistor", "Connector"],
    "circuit board": ["Circuit board", "Capacitor", "Resistor", "Connector"],
    "ic": ["CPU", "RAM", "Motherboard", "Circuit board"],
    "microprocessor": ["CPU", "Motherboard"],
    "cpu": ["CPU", "Motherboard"],
    "ram": ["RAM", "Motherboard"],
    "memory": ["RAM", "Motherboard"],
    "motherboard": ["Motherboard", "CPU", "RAM", "Capacitor", "Connector"],
    "logic board": ["Motherboard", "Circuit board", "CPU", "RAM"],
    "power": ["Power supply component", "Capacitor", "Resistor", "Electronic cable"],
    "smps": ["Power supply component", "Capacitor", "Electronic cable"],
    "capacitor": ["Capacitor", "Resistor", "Circuit board"],
    "passive": ["Capacitor", "Resistor"],
    "storage": ["Storage device", "Connector", "Electronic cable"],
    "precious metal": ["Circuit board", "CPU", "RAM", "Connector", "Motherboard"],
    "cable": ["Electronic cable", "Connector"],
}

_REQUIREMENT_TO_SERVICES: dict[str, set[str]] = {
    "direct component reuse": {"Component Harvesting", "Refurbishment & Re-Testing"},
    "reuse": {"Component Harvesting", "Refurbishment & Re-Testing"},
    "refurbishment & repair": {
        "Refurbishment & Re-Testing",
        "Component Harvesting",
        "Certified Data Sanitization",
    },
    "refurbishment": {"Refurbishment & Re-Testing", "Component Harvesting"},
    "repair": {"Refurbishment & Re-Testing", "Component Harvesting"},
    "precious metal recovery": {
        "PCB Precious Metal Recovery",
        "Automated Sorting & Shredding",
    },
    "recycling": {
        "PCB Precious Metal Recovery",
        "Automated Sorting & Shredding",
        "Hazardous Capacitor & Battery Handling",
    },
    "hazardous material containment": {
        "Hazardous Capacitor & Battery Handling",
        "PCB Precious Metal Recovery",
    },
    "bulk e-waste recycling": {
        "Automated Sorting & Shredding",
        "PCB Precious Metal Recovery",
        "Certified Data Sanitization",
    },
}

_LOCATION_STOPWORDS = {
    "street",
    "st",
    "road",
    "rd",
    "ave",
    "avenue",
    "park",
    "suite",
    "bldg",
    "building",
    "floor",
    "sector",
    "block",
    "industrial",
    "area",
    "zone",
    "near",
}


def infer_component_categories_from_ewaste(ewaste_categories: list[str]) -> list[str]:
    """Derive ReMatriX AI component categories from accepted e-waste stream labels."""
    matched: list[str] = []
    seen: set[str] = set()
    for raw in ewaste_categories:
        lower = raw.strip().lower()
        for comp in RECYCLER_COMPONENT_CATEGORIES:
            if comp.lower() in lower and comp not in seen:
                seen.add(comp)
                matched.append(comp)
        for keyword, mapped in _EWASTE_TO_COMPONENTS_MAP.items():
            if keyword in lower:
                for comp in mapped:
                    if comp not in seen:
                        seen.add(comp)
                        matched.append(comp)
    if not matched:
        return ["Circuit board", "Connector"]
    return matched


def serialize_recycler_doc(row: dict[str, Any]) -> VerifiedRecyclerDirectoryItem:
    accepted_ewaste = list(row.get("accepted_categories") or [])
    accepted_components = list(row.get("accepted_component_categories") or [])
    if not accepted_components and accepted_ewaste:
        accepted_components = infer_component_categories_from_ewaste(accepted_ewaste)

    services = list(row.get("recycling_services") or [])
    if not services:
        services = ["Component Harvesting", "PCB Precious Metal Recovery"]

    service_location = (row.get("service_location") or "").strip()
    if not service_location:
        service_location = (row.get("address") or "").strip()

    return VerifiedRecyclerDirectoryItem(
        id=str(row.get("user_id") or row["_id"]),
        user_id=str(row["user_id"]) if row.get("user_id") else None,
        organization_name=row["organization_name"],
        contact_person=row["contact_person"],
        email=row["email"],
        mobile_number=row["mobile_number"],
        address=row["address"],
        service_location=service_location,
        accepted_categories=accepted_ewaste,
        accepted_component_categories=accepted_components,
        recycling_services=services,
        capabilities_summary=row.get("capabilities_summary"),
        business_document_count=len(row.get("business_documents") or []),
        is_active=bool(row.get("is_active", True)),
        is_demonstration_data=bool(row.get("is_demonstration_data", False)),
        verification_status=row.get("verification_status", "VERIFIED"),
        verification_notes=row.get("verification_notes"),
        verified_at=row.get("verified_at"),
    )


def _recycler_matches_filters(
    item: VerifiedRecyclerDirectoryItem,
    *,
    location: str | None = None,
    component_category: str | None = None,
    service_type: str | None = None,
    ewaste_type: str | None = None,
) -> bool:
    if location and location.strip():
        loc_lower = location.strip().lower()
        haystack = f"{item.service_location} {item.address}".lower()
        tokens = [t for t in re.split(r"[\s,;/-]+", loc_lower) if len(t) >= 2]
        if not any(tok in haystack for tok in tokens):
            return False

    if ewaste_type and ewaste_type.strip():
        ew_lower = ewaste_type.strip().lower()
        if not any(
            ew_lower == c.lower() or ew_lower in c.lower() or c.lower() in ew_lower
            for c in item.accepted_categories
        ):
            return False

    if component_category and component_category.strip():
        comp_lower = component_category.strip().lower()
        comp_match = any(comp_lower == c.lower() or comp_lower in c.lower() for c in item.accepted_component_categories)
        ewaste_match = any(comp_lower in c.lower() for c in item.accepted_categories)
        if not comp_match and not ewaste_match:
            return False

    if service_type and service_type.strip():
        srv_lower = service_type.strip().lower()
        if not any(srv_lower == s.lower() or srv_lower in s.lower() for s in item.recycling_services):
            return False

    return True


async def list_verified_recyclers(
    db: AsyncDatabase,
    *,
    search: str | None = None,
    location: str | None = None,
    category: str | None = None,
    component_category: str | None = None,
    service_type: str | None = None,
    verified_only: bool = True,
    include_inactive: bool = False,
    verification_status: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[VerifiedRecyclerDirectoryItem], int]:
    """Search and filter recyclers in MongoDB across location, component category, e-waste type & services."""
    query: dict[str, Any] = {}
    if not include_inactive:
        query["is_active"] = True
    if verification_status and verification_status.strip():
        query["verification_status"] = verification_status.strip().upper()
    elif verified_only:
        query["verification_status"] = "VERIFIED"

    if search and search.strip():
        escaped = re.escape(search.strip())
        pattern = {"$regex": escaped, "$options": "i"}
        query["$or"] = [
            {"organization_name": pattern},
            {"address": pattern},
            {"service_location": pattern},
            {"contact_person": pattern},
            {"accepted_categories": pattern},
            {"accepted_component_categories": pattern},
            {"recycling_services": pattern},
        ]

    rows = await (
        db[cols.RECYCLERS]
        .find(query)
        .sort("created_at", DESCENDING)
        .to_list(length=500)
    )
    items = [serialize_recycler_doc(row) for row in rows]
    filtered = [
        item
        for item in items
        if _recycler_matches_filters(
            item,
            location=location,
            component_category=component_category,
            service_type=service_type,
            ewaste_type=category,
        )
    ]

    total = len(filtered)
    start = max(0, (page - 1) * page_size)
    end = start + min(max(1, page_size), 100)
    return filtered[start:end], total


async def _find_recycler_doc(db: AsyncDatabase, recycler_id: str) -> dict[str, Any]:
    rec_oid = cols.parse_object_id(recycler_id, field_name="recycler_id")
    row = await db[cols.RECYCLERS].find_one({"$or": [{"_id": rec_oid}, {"user_id": rec_oid}]})
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recycler record not found.")
    return row


async def get_recycler_detail(db: AsyncDatabase, recycler_id: str) -> VerifiedRecyclerDirectoryItem:
    row = await _find_recycler_doc(db, recycler_id)
    return serialize_recycler_doc(row)


def _tokenize_location(text: str) -> set[str]:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", (text or "").lower())
    return {
        tok
        for tok in cleaned.split()
        if len(tok) >= 3 and tok not in _LOCATION_STOPWORDS
    }


def _score_recycler_match(
    item: VerifiedRecyclerDirectoryItem,
    *,
    requested_components: list[str],
    requested_ewaste: list[str],
    requested_location: str | None,
    recovery_requirement: str | None,
    required_services: list[str],
) -> RecyclerMatchResult:
    # 1. Component & E-waste capability score (max 45 pts)
    matched_comps: list[str] = []
    for req_comp in requested_components:
        req_l = req_comp.strip().lower()
        if any(req_l == c.lower() or req_l in c.lower() for c in item.accepted_component_categories) or any(
            req_l in e.lower() for e in item.accepted_categories
        ):
            matched_comps.append(req_comp)

    matched_ewaste: list[str] = []
    for req_ew in requested_ewaste:
        req_l = req_ew.strip().lower()
        if any(
            req_l == c.lower() or req_l in c.lower() or c.lower() in req_l
            for c in item.accepted_categories
        ):
            matched_ewaste.append(req_ew)

    total_targets = max(1, len(requested_components) + len(requested_ewaste))
    if not requested_components and not requested_ewaste:
        capability_score = 32.0
    else:
        matched_count = len(matched_comps) + len(matched_ewaste)
        capability_score = round(45.0 * min(1.0, matched_count / total_targets), 1)
        if matched_count == 0 and requested_components:
            # Give minor general electronic processing credit only if they process PCBs
            if any("circuit" in c.lower() or "pcb" in c.lower() for c in item.accepted_categories):
                capability_score = 12.0

    # 2. Recycling service & material recovery alignment (max 30 pts)
    target_services: set[str] = set()
    if recovery_requirement and recovery_requirement.strip():
        req_key = recovery_requirement.strip().lower()
        for k, srv_set in _REQUIREMENT_TO_SERVICES.items():
            if k in req_key or req_key in k:
                target_services.update(srv_set)
    for srv in required_services:
        if srv and srv.strip():
            target_services.add(srv.strip())

    matched_services: list[str] = []
    if target_services:
        for srv in item.recycling_services:
            if any(srv.lower() == t.lower() or t.lower() in srv.lower() for t in target_services):
                matched_services.append(srv)
        service_score = 30.0 if matched_services else 8.0
    else:
        matched_services = item.recycling_services[:2]
        service_score = 22.0

    # 3. Service area / location score (max 25 pts)
    location_match = False
    if requested_location and requested_location.strip():
        req_tokens = _tokenize_location(requested_location)
        rec_text = f"{item.service_location} {item.address}".lower()
        rec_tokens = _tokenize_location(rec_text)
        overlap = req_tokens.intersection(rec_tokens)
        if overlap:
            location_match = True
            location_score = 25.0
        elif any(tag in rec_text for tag in ("national", "nationwide", "remote", "mail-in", "pan-india", "all")):
            location_match = True
            location_score = 18.0
        else:
            location_score = 4.0
    else:
        location_score = 15.0

    total_score = round(min(100.0, capability_score + service_score + location_score), 1)
    if total_score >= 75.0:
        tier = "Strong Match"
    elif total_score >= 50.0:
        tier = "Good Match"
    elif total_score >= 25.0:
        tier = "Partial Match"
    else:
        tier = "Low Match"

    reasons: list[str] = []
    if matched_comps:
        reasons.append(f"Accepts component categories: {', '.join(matched_comps)}")
    if matched_ewaste:
        reasons.append(f"Accepts e-waste stream(s): {', '.join(matched_ewaste)}")
    if matched_services and target_services:
        reasons.append(f"Supports recovery service(s): {', '.join(matched_services)}")
    if location_match and requested_location:
        reasons.append(f"Serves requested location ({item.service_location})")
    elif requested_location:
        reasons.append(f"Outside immediate area ({item.service_location}); shipping/transfer may apply")
    if item.is_demonstration_data:
        reasons.append("Sample demonstration recycler record (for development preview)")

    return RecyclerMatchResult(
        recycler=item,
        match_score=total_score,
        match_tier=tier,
        score_breakdown={
            "capability_score": capability_score,
            "service_score": round(service_score, 1),
            "location_score": round(location_score, 1),
        },
        matched_component_categories=matched_comps,
        matched_ewaste_categories=matched_ewaste,
        matched_services=matched_services,
        location_match=location_match,
        match_reasons=reasons or ["Verified recycling organization active in directory"],
    )


async def match_recyclers(
    db: AsyncDatabase,
    *,
    owner_id: ObjectId,
    payload: RecyclerMatchRequest,
) -> RecyclerMatchResponse:
    """Match identified e-waste scans, collection requests, or component specs to verified recyclers."""
    component_cats = [c.strip() for c in payload.component_categories if c.strip()]
    ewaste_cats = [c.strip() for c in payload.ewaste_categories if c.strip()]
    service_location = payload.service_location.strip() if payload.service_location else None
    recovery_req = payload.recovery_requirement.strip() if payload.recovery_requirement else None

    if payload.analysis_id:
        a_oid = cols.parse_object_id(payload.analysis_id, field_name="analysis_id")
        analysis = await db[cols.ANALYSES].find_one(
            {"$or": [{"_id": a_oid}, {"image_id": a_oid}], "owner_id": owner_id}
        )
        if not analysis:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found.")

        resolved_aid = analysis["_id"]
        if analysis.get("board_type") and analysis["board_type"] not in ewaste_cats:
            ewaste_cats.append(analysis["board_type"])

        comp_docs = await db[cols.DETECTED_COMPONENTS].find(
            {"analysis_id": resolved_aid, "owner_id": owner_id}
        ).to_list(length=100)
        for comp in comp_docs:
            cat = comp.get("category")
            if cat and cat not in component_cats:
                component_cats.append(cat)

        if not recovery_req:
            rec_docs = await (
                db[cols.AI_RECOMMENDATIONS]
                .find({"analysis_id": resolved_aid, "owner_id": owner_id})
                .sort("created_at", DESCENDING)
                .to_list(length=20)
            )
            if rec_docs:
                top_path = rec_docs[0].get("recommended_pathway", "")
                if top_path == "Reuse":
                    recovery_req = "Direct Component Reuse"
                elif top_path in {"Refurbishment", "Repair"}:
                    recovery_req = "Refurbishment & Repair"
                elif top_path == "Recycling":
                    recovery_req = "Precious Metal Recovery"

    if payload.collection_request_id:
        c_oid = cols.parse_object_id(payload.collection_request_id, field_name="collection_request_id")
        col_req = await db[cols.COLLECTION_REQUESTS].find_one({"_id": c_oid, "customer_id": owner_id})
        if not col_req:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Collection request not found.")
        if col_req.get("ewaste_category") and col_req["ewaste_category"] not in ewaste_cats:
            ewaste_cats.append(col_req["ewaste_category"])
        if not service_location and col_req.get("pickup_address"):
            service_location = col_req["pickup_address"]

    verified_rows = await (
        db[cols.RECYCLERS]
        .find({"verification_status": "VERIFIED", "is_active": True})
        .sort("created_at", DESCENDING)
        .to_list(length=500)
    )
    recyclers = [serialize_recycler_doc(row) for row in verified_rows]

    scored = [
        _score_recycler_match(
            item,
            requested_components=component_cats,
            requested_ewaste=ewaste_cats,
            requested_location=service_location,
            recovery_requirement=recovery_req,
            required_services=payload.required_services,
        )
        for item in recyclers
    ]
    scored.sort(key=lambda r: (r.match_score, r.location_match), reverse=True)
    top_matches = scored[: payload.limit]

    return RecyclerMatchResponse(
        query_summary={
            "analysis_id": payload.analysis_id,
            "collection_request_id": payload.collection_request_id,
            "component_categories": component_cats,
            "ewaste_categories": ewaste_cats,
            "service_location": service_location,
            "recovery_requirement": recovery_req,
            "required_services": payload.required_services,
        },
        total_verified_evaluated=len(recyclers),
        total_matches=len(top_matches),
        matches=top_matches,
    )


def _serialize_delivery(doc: dict[str, Any]) -> DeliveryRequestRead:
    return DeliveryRequestRead(
        id=str(doc["_id"]),
        customer_id=str(doc["customer_id"]),
        customer_name=doc["customer_name"],
        customer_email=doc["customer_email"],
        recycler_id=str(doc["recycler_id"]),
        recycler_user_id=str(doc["recycler_user_id"]) if doc.get("recycler_user_id") else None,
        recycler_name=doc["recycler_name"],
        recycler_service_location=doc.get("recycler_service_location", ""),
        analysis_id=str(doc["analysis_id"]) if doc.get("analysis_id") else None,
        collection_request_id=str(doc["collection_request_id"]) if doc.get("collection_request_id") else None,
        batch_title=doc["batch_title"],
        ewaste_category=doc["ewaste_category"],
        component_categories=list(doc.get("component_categories") or []),
        recovery_requirement=doc.get("recovery_requirement", "Direct Component Reuse"),
        quantity=int(doc.get("quantity", 1)),
        estimated_weight_kg=float(doc.get("estimated_weight_kg", 1.0)),
        pickup_address=doc["pickup_address"],
        service_location=doc.get("service_location", ""),
        match_score=doc.get("match_score"),
        match_reasons=list(doc.get("match_reasons") or []),
        status=doc["status"],
        status_notes=doc.get("status_notes"),
        notes=doc.get("notes"),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


async def create_delivery_request(
    db: AsyncDatabase,
    *,
    creator_user: dict[str, Any],
    payload: DeliveryRequestCreate,
) -> DeliveryRequestRead:
    """Create a MongoDB delivery request dispatching e-waste to a verified recycler."""
    recycler_doc = await _find_recycler_doc(db, payload.recycler_id)
    if recycler_doc.get("verification_status") != "VERIFIED" or not recycler_doc.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Delivery requests can only be routed to active verified recyclers.",
        )

    recycler_item = serialize_recycler_doc(recycler_doc)
    owner_oid: ObjectId = creator_user["_id"]
    is_admin = creator_user.get("role") == "administrator"

    analysis_oid: ObjectId | None = None
    component_cats = [c.strip() for c in payload.component_categories if c.strip()]
    if payload.analysis_id:
        a_oid = cols.parse_object_id(payload.analysis_id, field_name="analysis_id")
        query = {"$or": [{"_id": a_oid}, {"image_id": a_oid}]}
        if not is_admin:
            query["owner_id"] = owner_oid
        analysis = await db[cols.ANALYSES].find_one(query)
        if not analysis:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked analysis record not found.")
        analysis_oid = analysis["_id"]
        if not component_cats:
            comps = await db[cols.DETECTED_COMPONENTS].find({"analysis_id": analysis_oid}).to_list(length=50)
            component_cats = list(dict.fromkeys(c["category"] for c in comps if c.get("category")))

    collection_oid: ObjectId | None = None
    customer_oid = owner_oid
    customer_name = creator_user["full_name"]
    customer_email = creator_user["email"]
    if payload.collection_request_id:
        c_oid = cols.parse_object_id(payload.collection_request_id, field_name="collection_request_id")
        col_query = {"_id": c_oid} if is_admin else {"_id": c_oid, "customer_id": owner_oid}
        col_doc = await db[cols.COLLECTION_REQUESTS].find_one(col_query)
        if not col_doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Collection request not found.")
        collection_oid = col_doc["_id"]
        customer_oid = col_doc["customer_id"]
        cust_user = await db[cols.USERS].find_one({"_id": customer_oid})
        if cust_user:
            customer_name = cust_user["full_name"]
            customer_email = cust_user["email"]

    effective_location = (payload.service_location or payload.pickup_address).strip()
    scored = _score_recycler_match(
        recycler_item,
        requested_components=component_cats,
        requested_ewaste=[payload.ewaste_category],
        requested_location=effective_location,
        recovery_requirement=payload.recovery_requirement,
        required_services=[],
    )

    now = cols.utc_now()
    rec_oid = recycler_doc["_id"]
    rec_user_oid = recycler_doc.get("user_id")
    delivery_doc = {
        "_id": ObjectId(),
        "customer_id": customer_oid,
        "customer_name": customer_name,
        "customer_email": customer_email,
        "recycler_id": rec_oid,
        "recycler_user_id": rec_user_oid,
        "recycler_name": recycler_item.organization_name,
        "recycler_service_location": recycler_item.service_location,
        "analysis_id": analysis_oid,
        "collection_request_id": collection_oid,
        "batch_title": payload.batch_title.strip(),
        "ewaste_category": payload.ewaste_category.strip(),
        "component_categories": component_cats,
        "recovery_requirement": payload.recovery_requirement.strip(),
        "quantity": payload.quantity,
        "estimated_weight_kg": payload.estimated_weight_kg,
        "pickup_address": payload.pickup_address.strip(),
        "service_location": effective_location,
        "match_score": scored.match_score,
        "match_reasons": scored.match_reasons,
        "status": "MATCHED" if (analysis_oid or collection_oid) else "PENDING",
        "status_notes": f"Assigned to {recycler_item.organization_name} ({scored.match_score}% compatibility).",
        "notes": payload.notes.strip() if payload.notes else None,
        "created_at": now,
        "updated_at": now,
    }
    await db[cols.DELIVERY_REQUESTS].insert_one(delivery_doc)

    if collection_oid:
        await db[cols.COLLECTION_REQUESTS].update_one(
            {"_id": collection_oid},
            {
                "$set": {
                    "matched_recycler_id": rec_oid,
                    "matched_recycler_name": recycler_item.organization_name,
                    "updated_at": now,
                }
            },
        )

    await db[cols.NOTIFICATIONS].insert_one(
        {
            "user_id": customer_oid,
            "title": f"Recycler Delivery Matched: {delivery_doc['batch_title']}",
            "message": f"Matched to verified recycler {recycler_item.organization_name} ({scored.match_score}% match).",
            "category": "RECYCLER_MATCH",
            "is_read": False,
            "created_at": now,
        }
    )
    if rec_user_oid:
        await db[cols.NOTIFICATIONS].insert_one(
            {
                "user_id": rec_user_oid,
                "title": f"New Matched Delivery: {delivery_doc['batch_title']}",
                "message": f"{payload.quantity} unit(s) ({payload.estimated_weight_kg} kg) routed from {customer_name}.",
                "category": "RECYCLER_DELIVERY",
                "is_read": False,
                "created_at": now,
            }
        )
    await db[cols.RECOVERY_HISTORY].insert_one(
        {
            "owner_id": customer_oid,
            "analysis_id": analysis_oid,
            "action_type": "RECYCLER_DELIVERY",
            "title": f"Matched Delivery to {recycler_item.organization_name}: {delivery_doc['batch_title']}",
            "device_name": delivery_doc["batch_title"],
            "category": delivery_doc["ewaste_category"],
            "status": delivery_doc["status"],
            "summary_metrics": {
                "match_score": scored.match_score,
                "quantity": payload.quantity,
                "estimated_weight_kg": payload.estimated_weight_kg,
            },
            "created_at": now,
        }
    )
    return _serialize_delivery(delivery_doc)


async def list_delivery_requests(
    db: AsyncDatabase,
    *,
    current_user: dict[str, Any],
    status_filter: str | None = None,
    recycler_id: str | None = None,
    limit: int = 100,
) -> list[DeliveryRequestRead]:
    role = current_user.get("role")
    query: dict[str, Any] = {}

    if role == "customer":
        query["customer_id"] = current_user["_id"]
    elif role == "recycler":
        rec_doc = await db[cols.RECYCLERS].find_one({"user_id": current_user["_id"]})
        or_clauses: list[dict[str, Any]] = [{"recycler_user_id": current_user["_id"]}]
        if rec_doc:
            or_clauses.append({"recycler_id": rec_doc["_id"]})
        query["$or"] = or_clauses
    elif role != "administrator":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role does not have access to recycler delivery requests.",
        )

    if status_filter and status_filter.strip():
        query["status"] = status_filter.strip().upper()
    if recycler_id and recycler_id.strip() and role == "administrator":
        r_oid = cols.parse_object_id(recycler_id, field_name="recycler_id")
        query["$or"] = [{"recycler_id": r_oid}, {"recycler_user_id": r_oid}]

    rows = await (
        db[cols.DELIVERY_REQUESTS]
        .find(query)
        .sort("created_at", DESCENDING)
        .limit(min(max(1, limit), 300))
        .to_list(length=min(max(1, limit), 300))
    )
    return [_serialize_delivery(doc) for doc in rows]


async def update_delivery_status(
    db: AsyncDatabase,
    *,
    current_user: dict[str, Any],
    delivery_id: str,
    payload: DeliveryStatusUpdate,
) -> DeliveryRequestRead:
    d_oid = cols.parse_object_id(delivery_id, field_name="delivery_id")
    existing = await db[cols.DELIVERY_REQUESTS].find_one({"_id": d_oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Delivery request not found.")

    role = current_user.get("role")
    updates: dict[str, Any] = {"updated_at": cols.utc_now()}

    if role == "customer":
        if existing["customer_id"] != current_user["_id"]:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Delivery request not found.")
        if payload.status != "CANCELLED":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Customers may only cancel pending or matched delivery requests.",
            )
        if existing["status"] in {"RECEIVED", "PROCESSING", "COMPLETED"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Deliveries already received or processed by a recycler cannot be cancelled.",
            )
        updates["status"] = "CANCELLED"
    elif role == "recycler":
        rec_doc = await db[cols.RECYCLERS].find_one({"user_id": current_user["_id"]})
        is_owner = existing.get("recycler_user_id") == current_user["_id"] or (
            rec_doc is not None and existing.get("recycler_id") == rec_doc["_id"]
        )
        if not is_owner:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Delivery request not found.")
        if current_user.get("verification_status") != "VERIFIED":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Recycler account is not verified.")
        if payload.status == "CANCELLED":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Recyclers should mark declined requests as REJECTED rather than CANCELLED.",
            )
        updates["status"] = payload.status
    elif role == "administrator":
        updates["status"] = payload.status
        if payload.recycler_id:
            new_rec = await _find_recycler_doc(db, payload.recycler_id)
            if new_rec.get("verification_status") != "VERIFIED" or not new_rec.get("is_active", True):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Target recycler must be active and verified.",
                )
            rec_item = serialize_recycler_doc(new_rec)
            updates["recycler_id"] = new_rec["_id"]
            updates["recycler_user_id"] = new_rec.get("user_id")
            updates["recycler_name"] = rec_item.organization_name
            updates["recycler_service_location"] = rec_item.service_location
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions.")

    if payload.status_notes is not None:
        updates["status_notes"] = payload.status_notes.strip()

    await db[cols.DELIVERY_REQUESTS].update_one({"_id": d_oid}, {"$set": updates})
    updated = await db[cols.DELIVERY_REQUESTS].find_one({"_id": d_oid}) or existing

    await db[cols.NOTIFICATIONS].insert_one(
        {
            "user_id": existing["customer_id"],
            "title": f"Recycling Delivery {updates['status']}: {existing['batch_title']}",
            "message": updates.get("status_notes")
            or f"Delivery status updated to {updates['status']} by {updated['recycler_name']}.",
            "category": "RECYCLER_DELIVERY",
            "is_read": False,
            "created_at": updates["updated_at"],
        }
    )
    return _serialize_delivery(updated)


async def admin_list_all_recyclers(
    db: AsyncDatabase,
    *,
    verification_status: str | None = None,
    search: str | None = None,
) -> list[VerifiedRecyclerDirectoryItem]:
    items, _ = await list_verified_recyclers(
        db=db,
        search=search,
        verified_only=False,
        include_inactive=True,
        verification_status=verification_status,
        page=1,
        page_size=200,
    )
    return items


async def admin_update_recycler(
    db: AsyncDatabase,
    *,
    admin_user: dict[str, Any],
    recycler_id: str,
    payload: AdminRecyclerUpdateRequest,
) -> VerifiedRecyclerDirectoryItem:
    rec_doc = await _find_recycler_doc(db, recycler_id)
    now = cols.utc_now()
    rec_updates: dict[str, Any] = {"updated_at": now}
    user_updates: dict[str, Any] = {"updated_at": now}

    if payload.organization_name is not None:
        val = payload.organization_name.strip()
        rec_updates["organization_name"] = val
        user_updates["recycler_profile.organization_name"] = val
    if payload.contact_person is not None:
        val = payload.contact_person.strip()
        rec_updates["contact_person"] = val
        user_updates["contact_person"] = val
        user_updates["full_name"] = val
        user_updates["recycler_profile.contact_person"] = val
    if payload.mobile_number is not None:
        val = payload.mobile_number.strip()
        rec_updates["mobile_number"] = val
        user_updates["mobile_number"] = val
    if payload.address is not None:
        val = payload.address.strip()
        rec_updates["address"] = val
        user_updates["recycler_profile.address"] = val
    if payload.service_location is not None:
        val = payload.service_location.strip()
        rec_updates["service_location"] = val
        user_updates["recycler_profile.service_location"] = val
    if payload.accepted_categories is not None:
        cleaned = [c.strip() for c in payload.accepted_categories if c.strip()]
        rec_updates["accepted_categories"] = cleaned
        user_updates["recycler_profile.accepted_categories"] = cleaned
        if payload.accepted_component_categories is None:
            inferred = infer_component_categories_from_ewaste(cleaned)
            rec_updates["accepted_component_categories"] = inferred
            user_updates["recycler_profile.accepted_component_categories"] = inferred
    if payload.accepted_component_categories is not None:
        cleaned_comp = [c.strip() for c in payload.accepted_component_categories if c.strip()]
        rec_updates["accepted_component_categories"] = cleaned_comp
        user_updates["recycler_profile.accepted_component_categories"] = cleaned_comp
    if payload.recycling_services is not None:
        cleaned_srv = [s.strip() for s in payload.recycling_services if s.strip()]
        rec_updates["recycling_services"] = cleaned_srv
        user_updates["recycler_profile.recycling_services"] = cleaned_srv
    if payload.capabilities_summary is not None:
        rec_updates["capabilities_summary"] = payload.capabilities_summary.strip()
    if payload.is_active is not None:
        rec_updates["is_active"] = payload.is_active
        user_updates["is_active"] = payload.is_active
    if payload.verification_notes is not None:
        val = payload.verification_notes.strip()
        rec_updates["verification_notes"] = val
        user_updates["recycler_profile.verification_notes"] = val
    if payload.verification_status is not None:
        ver_status = payload.verification_status
        verified_at = now if ver_status == "VERIFIED" else None
        rec_updates["verification_status"] = ver_status
        rec_updates["verified_at"] = verified_at
        rec_updates["verified_by_id"] = admin_user["_id"]
        user_updates["verification_status"] = ver_status
        user_updates["recycler_profile.verified_at"] = verified_at
        user_updates["recycler_profile.verified_by_id"] = str(admin_user["_id"])

    await db[cols.RECYCLERS].update_one({"_id": rec_doc["_id"]}, {"$set": rec_updates})
    if rec_doc.get("user_id") and len(user_updates) > 1:
        await db[cols.USERS].update_one({"_id": rec_doc["user_id"]}, {"$set": user_updates})

    refreshed = await db[cols.RECYCLERS].find_one({"_id": rec_doc["_id"]}) or rec_doc
    return serialize_recycler_doc(refreshed)


# Clearly marked placeholder demonstration data for development ONLY (never uses real entity details).
SAMPLE_DEMO_RECYCLERS: tuple[dict[str, Any], ...] = (
    {
        "organization_name": "[Sample Demo] SiliconLoop Component Recovery",
        "contact_person": "Sample Coordinator A",
        "email": "siliconloop.demo@rematrix.example",
        "mobile_number": "+1 555 010 1101",
        "address": "Sample Industrial Lot 10, Placeholder Metro Zone (Demo Data)",
        "service_location": "Bengaluru / Chennai / Regional",
        "accepted_categories": [
            "Printed Circuit Boards (PCBs)",
            "ICs & Microprocessors",
            "Consumer & Enterprise Logic Boards",
            "RAM",
            "CPUs",
            "Motherboards",
        ],
        "accepted_component_categories": ["RAM", "CPU", "Motherboard", "Circuit board", "Storage device"],
        "recycling_services": [
            "Component Harvesting",
            "Refurbishment & Re-Testing",
            "Certified Data Sanitization",
        ],
        "capabilities_summary": "Demonstration record illustrating high-value IC, RAM, CPU, and motherboard recovery.",
    },
    {
        "organization_name": "[Sample Demo] UrbanOre Precious Metals Lab",
        "contact_person": "Sample Coordinator B",
        "email": "urbanore.demo@rematrix.example",
        "mobile_number": "+1 555 010 2202",
        "address": "Sample Recovery Hub 24, Placeholder Tech District (Demo Data)",
        "service_location": "Hyderabad / Pune / Nationwide",
        "accepted_categories": [
            "Printed Circuit Boards (PCBs)",
            "Precious Metal Recovery Scrap",
            "Capacitors & Passive Components",
            "Power Electronics & MOSFETs",
        ],
        "accepted_component_categories": ["Circuit board", "Capacitor", "Resistor", "Connector", "Electronic cable"],
        "recycling_services": [
            "PCB Precious Metal Recovery",
            "Automated Sorting & Shredding",
            "Hazardous Capacitor & Battery Handling",
        ],
        "capabilities_summary": "Demonstration record illustrating gold/copper/palladium board refining and passive part sorting.",
    },
    {
        "organization_name": "[Sample Demo] VoltSafe Power & Module Recyclers",
        "contact_person": "Sample Coordinator C",
        "email": "voltsafe.demo@rematrix.example",
        "mobile_number": "+1 555 010 3303",
        "address": "Sample Compliance Annex 7, Placeholder Port Zone (Demo Data)",
        "service_location": "Mumbai / Delhi / Nationwide",
        "accepted_categories": [
            "SMPS & Industrial Power Units",
            "Power Electronics & MOSFETs",
            "Capacitors & Passive Components",
        ],
        "accepted_component_categories": ["Power supply component", "Capacitor", "Connector", "Electronic cable"],
        "recycling_services": [
            "Hazardous Capacitor & Battery Handling",
            "Refurbishment & Re-Testing",
            "PCB Precious Metal Recovery",
        ],
        "capabilities_summary": "Demonstration record illustrating safe capacitor discharge, PSU recovery, and transformer recycling.",
    },
)


async def admin_seed_demo_recyclers(db: AsyncDatabase, *, admin_user: dict[str, Any]) -> DemoSeedResponse:
    """Insert clearly labeled sample demonstration recyclers into MongoDB for development testing."""
    now = cols.utc_now()
    inserted = 0
    existing = 0

    for item in SAMPLE_DEMO_RECYCLERS:
        found = await db[cols.RECYCLERS].find_one({"email": item["email"]})
        if found:
            existing += 1
            continue
        doc = {
            "_id": ObjectId(),
            "organization_name": item["organization_name"],
            "contact_person": item["contact_person"],
            "email": item["email"],
            "mobile_number": item["mobile_number"],
            "address": item["address"],
            "service_location": item["service_location"],
            "accepted_categories": list(item["accepted_categories"]),
            "accepted_component_categories": list(item["accepted_component_categories"]),
            "recycling_services": list(item["recycling_services"]),
            "capabilities_summary": item["capabilities_summary"],
            "business_documents": [{"filename": "sample_demo_permit_placeholder.txt", "demo": True}],
            "verification_status": "VERIFIED",
            "verification_notes": "Sample demonstration record seeded by administrator for development/testing.",
            "verified_at": now,
            "verified_by_id": admin_user["_id"],
            "is_active": True,
            "is_demonstration_data": True,
            "created_at": now,
            "updated_at": now,
        }
        await db[cols.RECYCLERS].insert_one(doc)
        inserted += 1

    return DemoSeedResponse(
        inserted_count=inserted,
        existing_count=existing,
        is_demonstration_data=True,
        message=(
            f"Seeded {inserted} clearly labeled sample demonstration recycler(s) "
            f"({existing} already existed). Placeholder records are strictly for development."
        ),
    )


async def build_recycler_metadata(db: AsyncDatabase) -> dict[str, Any]:
    category_filter = {"category_type": {"$in": ["component", "ewaste"]}}
    has_managed_categories = await db[cols.ADMIN_CATEGORIES].count_documents(category_filter) > 0
    managed_categories = (
        await db[cols.ADMIN_CATEGORIES]
        .find({**category_filter, "is_active": True}, {"category_type": 1, "name": 1})
        .sort("name", 1)
        .to_list(length=500)
        if has_managed_categories
        else []
    )
    component_categories = (
        [row["name"] for row in managed_categories if row["category_type"] == "component"]
        if has_managed_categories
        else list(RECYCLER_COMPONENT_CATEGORIES)
    )
    ewaste_categories = (
        [row["name"] for row in managed_categories if row["category_type"] == "ewaste"]
        if has_managed_categories
        else list(RECYCLER_EWASTE_CATEGORIES)
    )
    return {
        "component_categories": component_categories,
        "ewaste_categories": ewaste_categories,
        "recycling_services": list(RECYCLING_SERVICES),
        "recovery_requirements": list(MATERIAL_RECOVERY_REQUIREMENTS),
        "delivery_statuses": list(DELIVERY_STATUSES),
        "production_data_notice": (
            "Production directory entries display verified registered recycling organizations. "
            "Sample demonstration records carry explicit [Sample Demo] labeling and RFC-2606 .example placeholders."
        ),
    }
