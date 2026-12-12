from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from typing import Any
import uuid
from bson import ObjectId
from fastapi import HTTPException, UploadFile, status
import jwt
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_opaque_token,
    hash_opaque_token,
    hash_password,
    verify_password,
)
from app.db import collections as cols
from app.schemas.auth import (
    AdminVerificationDecisionRequest,
    ChangePasswordRequest,
    CustomerRegisterRequest,
    LoginRequest,
    ProfileUpdateRequest,
    ResetPasswordRequest,
    TokenPairResponse,
)
from app.schemas.user import UserRead, validate_mobile_digits, validate_password_strength
from app.services.notification_service import notification_service
from app.services.recycler_service import infer_component_categories_from_ewaste

ALLOWED_DOC_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp"}


def serialize_user_for_read(user_doc: dict[str, Any]) -> UserRead:
    """Serialize a raw MongoDB user document into a safe UserRead schema without secrets."""
    safe = cols.serialize_doc(user_doc) or {}
    safe.pop("hashed_password", None)
    safe.pop("token_version", None)
    return UserRead.model_validate(safe)


async def _store_verification_document(file: UploadFile, role_prefix: str) -> dict[str, Any]:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_DOC_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported document format '{suffix}'. Allowed: {', '.join(sorted(ALLOWED_DOC_EXTENSIONS))}",
        )

    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Uploaded document '{file.filename}' is empty.",
        )

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Document '{file.filename}' exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.",
        )

    target_dir = settings.AUTH_DOCUMENTS_DIR / role_prefix
    target_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{suffix}"
    destination = target_dir / stored_name
    destination.write_bytes(content)

    return {
        "filename": file.filename or stored_name,
        "stored_path": str(destination),
        "content_type": file.content_type or "application/octet-stream",
        "size_bytes": len(content),
    }


async def _create_user_account(
    db: AsyncDatabase,
    *,
    email: str,
    full_name: str,
    mobile_number: str,
    password: str,
    role: str,
    verification_status: str,
    agent_profile: dict[str, Any] | None = None,
    recycler_profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    normalized_email = email.strip().lower()
    existing = await db[cols.USERS].find_one({"email": normalized_email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    now = cols.utc_now()
    doc: dict[str, Any] = {
        "email": normalized_email,
        "full_name": full_name.strip(),
        "mobile_number": mobile_number.strip(),
        "hashed_password": hash_password(password),
        "role": role,
        "is_active": True,
        "is_email_verified": False,
        "verification_status": verification_status,
        "token_version": 1,
        "agent_profile": agent_profile,
        "recycler_profile": recycler_profile,
        "created_at": now,
        "updated_at": now,
    }
    try:
        res = await db[cols.USERS].insert_one(doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc

    doc["_id"] = res.inserted_id

    raw_verification_token = generate_opaque_token()
    await db[cols.VERIFICATION_TOKENS].insert_one(
        {
            "user_id": res.inserted_id,
            "token_hash": hash_opaque_token(raw_verification_token),
            "expires_at": now + timedelta(hours=settings.ACCOUNT_VERIFICATION_EXPIRE_HOURS),
            "used_at": None,
            "created_at": now,
        }
    )
    notification_service.send_account_verification(normalized_email, raw_verification_token)
    return doc


async def register_customer(db: AsyncDatabase, payload: CustomerRegisterRequest) -> TokenPairResponse:
    user_doc = await _create_user_account(
        db,
        email=payload.email,
        full_name=payload.full_name,
        mobile_number=payload.mobile_number,
        password=payload.password,
        role="customer",
        verification_status="VERIFIED",
    )
    now = cols.utc_now()
    await db[cols.CUSTOMER_PROFILES].insert_one(
        {
            "user_id": user_doc["_id"],
            "full_name": user_doc["full_name"],
            "email": user_doc["email"],
            "mobile_number": user_doc["mobile_number"],
            "preferred_address": None,
            "total_analyses": 0,
            "total_collections": 0,
            "created_at": now,
            "updated_at": now,
        }
    )
    await db[cols.NOTIFICATIONS].insert_one(
        {
            "user_id": user_doc["_id"],
            "title": "Welcome to ReMatriX AI",
            "message": "Your customer account is active. Upload a PCB image or schedule an e-waste pickup to begin.",
            "category": "SYSTEM",
            "is_read": False,
            "created_at": now,
        }
    )
    return _issue_token_pair(user_doc)


async def register_collecting_agent(
    db: AsyncDatabase,
    *,
    full_name: str,
    email: str,
    mobile_number: str,
    password: str,
    confirm_password: str,
    address: str,
    service_area: str,
    identification_document: UploadFile,
) -> TokenPairResponse:
    if password != confirm_password:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Passwords do not match.")

    try:
        validated_mobile = validate_mobile_digits(mobile_number)
        validate_password_strength(password)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc

    doc_meta = await _store_verification_document(identification_document, role_prefix="agents")
    agent_profile = {
        "address": address.strip(),
        "service_area": service_area.strip(),
        "id_document_filename": doc_meta["filename"],
        "id_document_path": doc_meta["stored_path"],
        "verification_notes": None,
        "verified_at": None,
        "verified_by_id": None,
    }
    user_doc = await _create_user_account(
        db,
        email=email,
        full_name=full_name,
        mobile_number=validated_mobile,
        password=password,
        role="collecting_agent",
        verification_status="PENDING_VERIFICATION",
        agent_profile=agent_profile,
    )
    return _issue_token_pair(user_doc)


def _parse_accepted_categories(raw_categories: str) -> list[str]:
    trimmed = raw_categories.strip()
    if not trimmed:
        return []
    if trimmed.startswith("["):
        parsed = json.loads(trimmed)
        return [str(item).strip() for item in parsed if str(item).strip()]
    return [item.strip() for item in trimmed.split(",") if item.strip()]


async def register_recycler(
    db: AsyncDatabase,
    *,
    organization_name: str,
    contact_person: str,
    email: str,
    mobile_number: str,
    password: str,
    confirm_password: str,
    address: str,
    accepted_categories_raw: str,
    business_documents: list[UploadFile],
    service_location: str = "",
    recycling_services_raw: str = "[]",
    accepted_component_categories_raw: str = "[]",
) -> TokenPairResponse:
    if password != confirm_password:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Passwords do not match.")

    try:
        validated_mobile = validate_mobile_digits(mobile_number)
        validate_password_strength(password)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc

    categories = _parse_accepted_categories(accepted_categories_raw)
    if not categories:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Please specify at least one accepted e-waste category.",
        )

    component_categories = _parse_accepted_categories(accepted_component_categories_raw)
    if not component_categories:
        component_categories = infer_component_categories_from_ewaste(categories)

    recycling_services = _parse_accepted_categories(recycling_services_raw)
    if not recycling_services:
        recycling_services = ["Component Harvesting", "PCB Precious Metal Recovery"]

    clean_service_location = (service_location or "").strip() or address.strip()

    if not business_documents:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Please upload at least one business verification document.",
        )

    stored_docs = [
        await _store_verification_document(doc, role_prefix="recyclers")
        for doc in business_documents
    ]

    recycler_profile = {
        "organization_name": organization_name.strip(),
        "contact_person": contact_person.strip(),
        "address": address.strip(),
        "service_location": clean_service_location,
        "accepted_categories": categories,
        "accepted_component_categories": component_categories,
        "recycling_services": recycling_services,
        "business_documents": stored_docs,
        "verification_notes": None,
        "verified_at": None,
        "verified_by_id": None,
    }
    user_doc = await _create_user_account(
        db,
        email=email,
        full_name=contact_person,
        mobile_number=validated_mobile,
        password=password,
        role="recycler",
        verification_status="PENDING_VERIFICATION",
        recycler_profile=recycler_profile,
    )

    now = cols.utc_now()
    await db[cols.RECYCLERS].insert_one(
        {
            "user_id": user_doc["_id"],
            "organization_name": recycler_profile["organization_name"],
            "contact_person": recycler_profile["contact_person"],
            "email": user_doc["email"],
            "mobile_number": user_doc["mobile_number"],
            "address": recycler_profile["address"],
            "service_location": clean_service_location,
            "accepted_categories": categories,
            "accepted_component_categories": component_categories,
            "recycling_services": recycling_services,
            "business_documents": stored_docs,
            "verification_status": "PENDING_VERIFICATION",
            "verified_at": None,
            "verified_by_id": None,
            "is_active": True,
            "is_demonstration_data": False,
            "created_at": now,
            "updated_at": now,
        }
    )
    return _issue_token_pair(user_doc)


async def authenticate_user(db: AsyncDatabase, payload: LoginRequest) -> TokenPairResponse:
    user_doc = await db[cols.USERS].find_one({"email": payload.email.strip().lower()})
    if not user_doc or not verify_password(payload.password, user_doc["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user_doc.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )
    if payload.expected_role and user_doc.get("role") != payload.expected_role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"This login portal is restricted to '{payload.expected_role}' accounts.",
        )

    return _issue_token_pair(user_doc)


async def refresh_access_tokens(db: AsyncDatabase, refresh_token: str) -> TokenPairResponse:
    try:
        claims = decode_token(refresh_token)
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        ) from exc

    if claims.get("type") != "refresh" or not claims.get("sub") or not claims.get("jti"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token payload.",
        )

    revoked = await db[cols.REVOKED_TOKENS].find_one({"jti": claims["jti"]})
    if revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked.",
        )

    user_oid = cols.parse_object_id(claims["sub"], field_name="sub")
    user_doc = await db[cols.USERS].find_one({"_id": user_oid})
    if not user_doc or not user_doc.get("is_active", True) or claims.get("tv") != user_doc.get("token_version", 1):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found, inactive, or session invalidated.",
        )
    return _issue_token_pair(user_doc)


async def logout_user(
    db: AsyncDatabase,
    access_claims: dict,
    user_doc: dict[str, Any],
    refresh_token: str | None = None,
) -> None:
    async def _revoke_claims(claims: dict) -> None:
        jti = claims.get("jti")
        exp = claims.get("exp")
        if not jti:
            return
        expires_at = (
            datetime.fromtimestamp(exp, tz=timezone.utc)
            if isinstance(exp, (int, float))
            else cols.utc_now() + timedelta(days=1)
        )
        await db[cols.REVOKED_TOKENS].update_one(
            {"jti": jti},
            {
                "$setOnInsert": {
                    "jti": jti,
                    "user_id": user_doc["_id"],
                    "expires_at": expires_at,
                    "created_at": cols.utc_now(),
                }
            },
            upsert=True,
        )

    await _revoke_claims(access_claims)
    if refresh_token:
        try:
            refresh_claims = decode_token(refresh_token)
            if refresh_claims.get("sub") == str(user_doc["_id"]):
                await _revoke_claims(refresh_claims)
        except jwt.PyJWTError:
            pass


async def request_password_reset(db: AsyncDatabase, email: str) -> None:
    user_doc = await db[cols.USERS].find_one({"email": email.strip().lower()})
    if not user_doc or not user_doc.get("is_active", True):
        return

    now = cols.utc_now()
    raw_token = generate_opaque_token()
    await db[cols.PASSWORD_RESET_TOKENS].insert_one(
        {
            "user_id": user_doc["_id"],
            "token_hash": hash_opaque_token(raw_token),
            "expires_at": now + timedelta(minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES),
            "used_at": None,
            "created_at": now,
        }
    )
    notification_service.send_password_reset(user_doc["email"], raw_token)


async def reset_password(db: AsyncDatabase, payload: ResetPasswordRequest) -> None:
    token_hash = hash_opaque_token(payload.token.strip())
    record = await db[cols.PASSWORD_RESET_TOKENS].find_one({"token_hash": token_hash})
    now = cols.utc_now()

    if not record or record.get("used_at") is not None or cols.ensure_utc(record["expires_at"]) < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset token is invalid or has expired.",
        )

    user_doc = await db[cols.USERS].find_one({"_id": record["user_id"]})
    if not user_doc or not user_doc.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Associated account is unavailable.",
        )

    await db[cols.USERS].update_one(
        {"_id": user_doc["_id"]},
        {
            "$set": {"hashed_password": hash_password(payload.new_password), "updated_at": now},
            "$inc": {"token_version": 1},
        },
    )
    await db[cols.PASSWORD_RESET_TOKENS].update_one(
        {"_id": record["_id"]},
        {"$set": {"used_at": now}},
    )


async def verify_account_email(db: AsyncDatabase, raw_token: str) -> dict[str, Any]:
    token_hash = hash_opaque_token(raw_token.strip())
    record = await db[cols.VERIFICATION_TOKENS].find_one({"token_hash": token_hash})
    now = cols.utc_now()

    if not record or record.get("used_at") is not None or cols.ensure_utc(record["expires_at"]) < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification token is invalid or has expired.",
        )

    user_doc = await db[cols.USERS].find_one({"_id": record["user_id"]})
    if not user_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    await db[cols.USERS].update_one(
        {"_id": user_doc["_id"]},
        {"$set": {"is_email_verified": True, "updated_at": now}},
    )
    await db[cols.VERIFICATION_TOKENS].update_one(
        {"_id": record["_id"]},
        {"$set": {"used_at": now}},
    )
    updated = await db[cols.USERS].find_one({"_id": user_doc["_id"]})
    return updated or user_doc


async def resend_account_verification(db: AsyncDatabase, user_doc: dict[str, Any]) -> None:
    now = cols.utc_now()
    raw_token = generate_opaque_token()
    await db[cols.VERIFICATION_TOKENS].insert_one(
        {
            "user_id": user_doc["_id"],
            "token_hash": hash_opaque_token(raw_token),
            "expires_at": now + timedelta(hours=settings.ACCOUNT_VERIFICATION_EXPIRE_HOURS),
            "used_at": None,
            "created_at": now,
        }
    )
    notification_service.send_account_verification(user_doc["email"], raw_token)


async def update_user_profile(
    db: AsyncDatabase,
    user_doc: dict[str, Any],
    payload: ProfileUpdateRequest,
) -> dict[str, Any]:
    now = cols.utc_now()
    updates: dict[str, Any] = {"updated_at": now}
    customer_updates: dict[str, Any] = {"updated_at": now}

    if payload.full_name is not None:
        updates["full_name"] = payload.full_name.strip()
        customer_updates["full_name"] = payload.full_name.strip()
    if payload.mobile_number is not None:
        updates["mobile_number"] = payload.mobile_number.strip()
        customer_updates["mobile_number"] = payload.mobile_number.strip()

    role = user_doc.get("role")
    if role == "customer":
        if payload.address is not None:
            customer_updates["preferred_address"] = payload.address.strip()
        await db[cols.CUSTOMER_PROFILES].update_one(
            {"user_id": user_doc["_id"]},
            {"$set": customer_updates},
            upsert=True,
        )

    if role == "collecting_agent" and user_doc.get("agent_profile"):
        if payload.address is not None:
            updates["agent_profile.address"] = payload.address.strip()
        if payload.service_area is not None:
            updates["agent_profile.service_area"] = payload.service_area.strip()

    if role == "recycler" and user_doc.get("recycler_profile"):
        rec_updates: dict[str, Any] = {"updated_at": now}
        if payload.organization_name is not None:
            val = payload.organization_name.strip()
            updates["recycler_profile.organization_name"] = val
            rec_updates["organization_name"] = val
        if payload.contact_person is not None:
            val = payload.contact_person.strip()
            updates["recycler_profile.contact_person"] = val
            updates["full_name"] = val
            rec_updates["contact_person"] = val
        if payload.address is not None:
            val = payload.address.strip()
            updates["recycler_profile.address"] = val
            rec_updates["address"] = val
        if payload.mobile_number is not None:
            rec_updates["mobile_number"] = payload.mobile_number.strip()
        if payload.accepted_categories is not None:
            cleaned = [c.strip() for c in payload.accepted_categories if c.strip()]
            if not cleaned:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Accepted categories cannot be empty.",
                )
            updates["recycler_profile.accepted_categories"] = cleaned
            rec_updates["accepted_categories"] = cleaned
            if payload.accepted_component_categories is None:
                inferred = infer_component_categories_from_ewaste(cleaned)
                updates["recycler_profile.accepted_component_categories"] = inferred
                rec_updates["accepted_component_categories"] = inferred
        if payload.service_location is not None:
            val = payload.service_location.strip()
            updates["recycler_profile.service_location"] = val
            rec_updates["service_location"] = val
        if payload.accepted_component_categories is not None:
            cleaned_comp = [c.strip() for c in payload.accepted_component_categories if c.strip()]
            updates["recycler_profile.accepted_component_categories"] = cleaned_comp
            rec_updates["accepted_component_categories"] = cleaned_comp
        if payload.recycling_services is not None:
            cleaned_srv = [s.strip() for s in payload.recycling_services if s.strip()]
            updates["recycler_profile.recycling_services"] = cleaned_srv
            rec_updates["recycling_services"] = cleaned_srv
        await db[cols.RECYCLERS].update_one({"user_id": user_doc["_id"]}, {"$set": rec_updates})

    await db[cols.USERS].update_one({"_id": user_doc["_id"]}, {"$set": updates})
    return await db[cols.USERS].find_one({"_id": user_doc["_id"]}) or user_doc


async def change_user_password(
    db: AsyncDatabase,
    user_doc: dict[str, Any],
    payload: ChangePasswordRequest,
) -> None:
    if not verify_password(payload.current_password, user_doc["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    await db[cols.USERS].update_one(
        {"_id": user_doc["_id"]},
        {
            "$set": {"hashed_password": hash_password(payload.new_password), "updated_at": cols.utc_now()},
            "$inc": {"token_version": 1},
        },
    )


async def admin_review_user_verification(
    db: AsyncDatabase,
    *,
    admin_user: dict[str, Any],
    target_user_id: str,
    decision: AdminVerificationDecisionRequest,
) -> dict[str, Any]:
    target_oid = cols.parse_object_id(target_user_id, field_name="user_id")
    target = await db[cols.USERS].find_one({"_id": target_oid})
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target user not found.")
    if target.get("role") not in {"collecting_agent", "recycler"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only collecting agent and recycler accounts require operational verification.",
        )

    now = cols.utc_now()
    verified_at = now if decision.status == "VERIFIED" else None
    updates: dict[str, Any] = {
        "verification_status": decision.status,
        "updated_at": now,
    }
    if target.get("agent_profile"):
        updates["agent_profile.verification_notes"] = decision.notes
        updates["agent_profile.verified_at"] = verified_at
        updates["agent_profile.verified_by_id"] = str(admin_user["_id"])
    if target.get("recycler_profile"):
        updates["recycler_profile.verification_notes"] = decision.notes
        updates["recycler_profile.verified_at"] = verified_at
        updates["recycler_profile.verified_by_id"] = str(admin_user["_id"])
        await db[cols.RECYCLERS].update_one(
            {"user_id": target_oid},
            {
                "$set": {
                    "verification_status": decision.status,
                    "verification_notes": decision.notes,
                    "verified_at": verified_at,
                    "verified_by_id": admin_user["_id"],
                    "updated_at": now,
                }
            },
        )

    await db[cols.USERS].update_one({"_id": target_oid}, {"$set": updates})
    return await db[cols.USERS].find_one({"_id": target_oid}) or target


def _issue_token_pair(user_doc: dict[str, Any]) -> TokenPairResponse:
    user_id = str(user_doc["_id"])
    tv = user_doc.get("token_version", 1)
    access = create_access_token(subject=user_id, extra_claims={"role": user_doc["role"], "tv": tv})
    refresh = create_refresh_token(subject=user_id, extra_claims={"tv": tv})
    return TokenPairResponse(
        access_token=access,
        refresh_token=refresh,
        user=serialize_user_for_read(user_doc),
    )
