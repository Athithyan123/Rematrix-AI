from collections.abc import Callable
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from pymongo.asynchronous.database import AsyncDatabase

from app.core.security import decode_token
from app.db import collections as cols
from app.db.mongodb import get_db

bearer_scheme = HTTPBearer(auto_error=False)


def get_token_claims(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    """Decode Bearer JWT access token and return validated claims."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_token(credentials.credentials)
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if payload.get("type") != "access" or not payload.get("sub") or not payload.get("jti"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type or payload.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload


async def get_current_user(
    claims: dict = Depends(get_token_claims),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    """Validate Bearer JWT access token against MongoDB revocation and token_version."""
    revoked = await db[cols.REVOKED_TOKENS].find_one({"jti": claims["jti"]})
    if revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been logged out.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_oid = cols.parse_object_id(claims["sub"], field_name="sub")
    user_doc = await db[cols.USERS].find_one({"_id": user_oid})
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user no longer exists.",
        )

    if claims.get("tv") != user_doc.get("token_version", 1):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session invalidated due to password change. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user_doc


async def get_current_active_user(current_user: dict = Depends(get_current_user)) -> dict:
    if not current_user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )
    return current_user


def require_roles(*allowed_roles: str) -> Callable[[dict], dict]:
    """RBAC dependency factory enforcing allowed user roles."""

    async def _role_dependency(current_user: dict = Depends(get_current_active_user)) -> dict:
        if current_user.get("role") not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access restricted to roles: {', '.join(allowed_roles)}.",
            )
        return current_user

    return _role_dependency


async def require_verified_account(current_user: dict = Depends(get_current_active_user)) -> dict:
    """Gate operational portals for Collecting Agents and Recyclers until verified."""
    if current_user.get("verification_status") != "VERIFIED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Account status is '{current_user.get('verification_status')}'. "
                "Administrator verification is required before accessing operational dashboards."
            ),
        )
    return current_user
