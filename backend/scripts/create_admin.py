"""CLI utility to provision an Administrator user safely in MongoDB without hardcoded credentials.

Usage:
    python scripts/create_admin.py --email admin@example.com --name "Platform Admin" --mobile "+15550101000"
"""

import argparse
import asyncio
import getpass
from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.security import hash_password  # noqa: E402
from app.db import collections as cols  # noqa: E402
from app.db.init_db import init_database  # noqa: E402
from app.db.mongodb import close_mongo_connection, connect_to_mongo  # noqa: E402


async def _create_admin(email: str, name: str, mobile: str, password: str) -> None:
    db = await connect_to_mongo()
    await init_database(db)
    normalized_email = email.strip().lower()
    existing = await db[cols.USERS].find_one({"email": normalized_email})
    if existing:
        print(f"Error: User with email '{email}' already exists.")
        await close_mongo_connection()
        sys.exit(1)

    now = cols.utc_now()
    res = await db[cols.USERS].insert_one(
        {
            "email": normalized_email,
            "full_name": name.strip(),
            "mobile_number": mobile.strip(),
            "hashed_password": hash_password(password),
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
    )
    print(f"Created administrator account for {normalized_email} (id={res.inserted_id}).")
    await close_mongo_connection()


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a ReMatriX AI administrator account in MongoDB.")
    parser.add_argument("--email", required=True, help="Administrator email address")
    parser.add_argument("--name", required=True, help="Administrator full name")
    parser.add_argument("--mobile", required=True, help="Administrator mobile number")
    args = parser.parse_args()

    password = getpass.getpass("Enter administrator password (min 8 chars, letters + digits): ")
    confirm = getpass.getpass("Confirm password: ")
    if password != confirm or len(password) < 8:
        print("Error: Passwords do not match or are shorter than 8 characters.")
        sys.exit(1)

    asyncio.run(_create_admin(args.email, args.name, args.mobile, password))


if __name__ == "__main__":
    main()
