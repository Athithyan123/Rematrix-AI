from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_active_user, get_token_claims
from app.db.mongodb import get_db
from app.schemas.auth import (
    ChangePasswordRequest,
    CustomerRegisterRequest,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    ProfileUpdateRequest,
    RefreshTokenRequest,
    ResetPasswordRequest,
    TokenPairResponse,
    VerifyAccountRequest,
)
from app.schemas.common import MessageResponse
from app.schemas.user import UserRead
from app.services.auth_service import (
    authenticate_user,
    change_user_password,
    logout_user,
    refresh_access_tokens,
    register_collecting_agent,
    register_customer,
    register_recycler,
    request_password_reset,
    resend_account_verification,
    reset_password,
    serialize_user_for_read,
    update_user_profile,
    verify_account_email,
)

router = APIRouter()


@router.post("/register", response_model=TokenPairResponse, status_code=status.HTTP_201_CREATED)
@router.post("/register/customer", response_model=TokenPairResponse, status_code=status.HTTP_201_CREATED)
async def register_customer_account(
    payload: CustomerRegisterRequest,
    db: AsyncDatabase = Depends(get_db),
) -> TokenPairResponse:
    """Register a Customer account in MongoDB and issue initial JWT tokens."""
    return await register_customer(db=db, payload=payload)


@router.post("/register/agent", response_model=TokenPairResponse, status_code=status.HTTP_201_CREATED)
async def register_agent_account(
    full_name: str = Form(..., min_length=2, max_length=120),
    email: str = Form(...),
    mobile_number: str = Form(..., min_length=8, max_length=30),
    password: str = Form(..., min_length=8, max_length=128),
    confirm_password: str = Form(..., min_length=8, max_length=128),
    address: str = Form(..., min_length=5, max_length=400),
    service_area: str = Form(..., min_length=2, max_length=160),
    identification_document: UploadFile = File(...),
    db: AsyncDatabase = Depends(get_db),
) -> TokenPairResponse:
    """Register a Collecting Agent account (pending verification) with ID document upload."""
    return await register_collecting_agent(
        db=db,
        full_name=full_name,
        email=email,
        mobile_number=mobile_number,
        password=password,
        confirm_password=confirm_password,
        address=address,
        service_area=service_area,
        identification_document=identification_document,
    )


@router.post("/register/recycler", response_model=TokenPairResponse, status_code=status.HTTP_201_CREATED)
async def register_recycler_account(
    organization_name: str = Form(..., min_length=2, max_length=180),
    contact_person: str = Form(..., min_length=2, max_length=120),
    email: str = Form(...),
    mobile_number: str = Form(..., min_length=8, max_length=30),
    password: str = Form(..., min_length=8, max_length=128),
    confirm_password: str = Form(..., min_length=8, max_length=128),
    address: str = Form(..., min_length=5, max_length=400),
    accepted_categories: str = Form(...),
    business_documents: list[UploadFile] = File(...),
    service_location: str = Form(default=""),
    recycling_services: str = Form(default="[]"),
    accepted_component_categories: str = Form(default="[]"),
    db: AsyncDatabase = Depends(get_db),
) -> TokenPairResponse:
    """Register a Recycler organization (pending verification) with verification documents."""
    return await register_recycler(
        db=db,
        organization_name=organization_name,
        contact_person=contact_person,
        email=email,
        mobile_number=mobile_number,
        password=password,
        confirm_password=confirm_password,
        address=address,
        accepted_categories_raw=accepted_categories,
        business_documents=business_documents,
        service_location=service_location,
        recycling_services_raw=recycling_services,
        accepted_component_categories_raw=accepted_component_categories,
    )


@router.post("/login", response_model=TokenPairResponse)
async def login(payload: LoginRequest, db: AsyncDatabase = Depends(get_db)) -> TokenPairResponse:
    """Centralized login authenticating email/password against MongoDB."""
    return await authenticate_user(db=db, payload=payload)


@router.post("/refresh", response_model=TokenPairResponse)
async def refresh_token(
    payload: RefreshTokenRequest,
    db: AsyncDatabase = Depends(get_db),
) -> TokenPairResponse:
    """Exchange a valid, unrevoked refresh token for a fresh JWT pair."""
    return await refresh_access_tokens(db=db, refresh_token=payload.refresh_token)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    payload: LogoutRequest | None = None,
    claims: dict = Depends(get_token_claims),
    current_user: dict = Depends(get_current_active_user),
    db: AsyncDatabase = Depends(get_db),
) -> MessageResponse:
    """Revoke current access token (and optional refresh token) in MongoDB."""
    await logout_user(
        db=db,
        access_claims=claims,
        user_doc=current_user,
        refresh_token=payload.refresh_token if payload else None,
    )
    return MessageResponse(message="Logged out successfully.")


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(
    payload: ForgotPasswordRequest,
    db: AsyncDatabase = Depends(get_db),
) -> MessageResponse:
    await request_password_reset(db=db, email=payload.email)
    return MessageResponse(
        message="If an active account matches that email, a password reset token has been dispatched."
    )


@router.post("/reset-password", response_model=MessageResponse)
async def complete_password_reset(
    payload: ResetPasswordRequest,
    db: AsyncDatabase = Depends(get_db),
) -> MessageResponse:
    await reset_password(db=db, payload=payload)
    return MessageResponse(message="Password has been reset successfully. You may now sign in.")


@router.post("/verify-email", response_model=UserRead)
async def verify_email(
    payload: VerifyAccountRequest,
    db: AsyncDatabase = Depends(get_db),
) -> UserRead:
    user_doc = await verify_account_email(db=db, raw_token=payload.token)
    return serialize_user_for_read(user_doc)


@router.post("/resend-verification", response_model=MessageResponse)
async def resend_verification(
    current_user: dict = Depends(get_current_active_user),
    db: AsyncDatabase = Depends(get_db),
) -> MessageResponse:
    await resend_account_verification(db=db, user_doc=current_user)
    return MessageResponse(message="Verification token dispatched.")


@router.get("/me", response_model=UserRead)
@router.get("/profile", response_model=UserRead)
async def read_profile(current_user: dict = Depends(get_current_active_user)) -> UserRead:
    """Return authenticated user profile including role-specific metadata."""
    return serialize_user_for_read(current_user)


@router.patch("/profile", response_model=UserRead)
async def patch_profile(
    payload: ProfileUpdateRequest,
    current_user: dict = Depends(get_current_active_user),
    db: AsyncDatabase = Depends(get_db),
) -> UserRead:
    updated = await update_user_profile(db=db, user_doc=current_user, payload=payload)
    return serialize_user_for_read(updated)


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    payload: ChangePasswordRequest,
    current_user: dict = Depends(get_current_active_user),
    db: AsyncDatabase = Depends(get_db),
) -> MessageResponse:
    await change_user_password(db=db, user_doc=current_user, payload=payload)
    return MessageResponse(message="Password updated successfully.")
