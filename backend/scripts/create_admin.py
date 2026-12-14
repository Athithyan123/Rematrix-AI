"""Provision one Administrator account using local environment variables.

Set ADMIN_BOOTSTRAP_EMAIL, ADMIN_BOOTSTRAP_PASSWORD, ADMIN_BOOTSTRAP_FULL_NAME,
and ADMIN_BOOTSTRAP_MOBILE_NUMBER in backend/.env or the process environment,
then run `python scripts/create_admin.py` from the backend directory.
"""

import asyncio
from pathlib import Path
import sys

from pydantic import EmailStr, Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict
from pymongo import ASCENDING
from pymongo.errors import DuplicateKeyError, PyMongoError

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import BACKEND_ENV_FILE
from app.core.security import hash_password
from app.db import collections as cols
from app.db.mongodb import close_mongo_connection, connect_to_mongo
from app.schemas.user import validate_mobile_digits, validate_password_strength


class AdminBootstrapSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ADMIN_BOOTSTRAP_EMAIL: EmailStr
    ADMIN_BOOTSTRAP_PASSWORD: str = Field(min_length=8, max_length=128)
    ADMIN_BOOTSTRAP_FULL_NAME: str = Field(min_length=2, max_length=120)
    ADMIN_BOOTSTRAP_MOBILE_NUMBER: str = Field(min_length=8, max_length=30)


def _load_bootstrap_settings() -> AdminBootstrapSettings:
    try:
        bootstrap_settings = AdminBootstrapSettings()
    except ValidationError:
        raise SystemExit(
            "Set valid ADMIN_BOOTSTRAP_EMAIL, ADMIN_BOOTSTRAP_PASSWORD, "
            "ADMIN_BOOTSTRAP_FULL_NAME, and ADMIN_BOOTSTRAP_MOBILE_NUMBER values."
        ) from None

    try:
        validate_password_strength(bootstrap_settings.ADMIN_BOOTSTRAP_PASSWORD)
        validate_mobile_digits(bootstrap_settings.ADMIN_BOOTSTRAP_MOBILE_NUMBER)
    except ValueError as exc:
        raise SystemExit(f"Invalid administrator bootstrap value: {exc}") from None

    return bootstrap_settings


async def _create_admin(bootstrap_settings: AdminBootstrapSettings) -> bool:
    email = str(bootstrap_settings.ADMIN_BOOTSTRAP_EMAIL).strip().lower()
    try:
        db = await connect_to_mongo()
        await db.command("ping")
        await db[cols.USERS].create_index(
            [("email", ASCENDING)],
            unique=True,
            name="uq_users_email",
        )

        existing = await db[cols.USERS].find_one({"email": email}, {"role": 1})
        if existing:
            if existing.get("role") != "administrator":
                raise RuntimeError(
                    "An account with the bootstrap email already exists with a different role; "
                    "refusing to change its role."
                )
            return False

        now = cols.utc_now()
        document = {
            "email": email,
            "full_name": bootstrap_settings.ADMIN_BOOTSTRAP_FULL_NAME.strip(),
            "mobile_number": validate_mobile_digits(
                bootstrap_settings.ADMIN_BOOTSTRAP_MOBILE_NUMBER
            ),
            "hashed_password": hash_password(bootstrap_settings.ADMIN_BOOTSTRAP_PASSWORD),
            "role": "administrator",
            "is_active": True,
            "is_email_verified": True,
            "verification_status": "VERIFIED",
            "token_version": 1,
            "agent_profile": None,
            "recycler_profile": None,
            "created_at": now,
            "updated_at": now,
        }

        try:
            await db[cols.USERS].insert_one(document)
        except DuplicateKeyError:
            existing = await db[cols.USERS].find_one({"email": email}, {"role": 1})
            if existing and existing.get("role") == "administrator":
                return False
            raise RuntimeError(
                "A user with the bootstrap email already exists; no account was created."
            ) from None
        return True
    except PyMongoError as exc:
        raise RuntimeError(
            f"MongoDB administrator bootstrap failed ({type(exc).__name__}); "
            "check Atlas network access and database permissions."
        ) from None
    finally:
        await close_mongo_connection()


def main() -> None:
    bootstrap_settings = _load_bootstrap_settings()
    created = asyncio.run(_create_admin(bootstrap_settings))
    if created:
        print("Administrator account created successfully.")
    else:
        print("Administrator account already exists; no changes were made.")
    print("Remove the ADMIN_BOOTSTRAP_* variables from backend/.env after provisioning.")


if __name__ == "__main__":
    main()
