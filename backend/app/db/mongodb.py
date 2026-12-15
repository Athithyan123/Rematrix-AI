"""Centralized PyMongo Async MongoDB connection manager, dependency provider, and health diagnostics."""

import logging
from typing import AsyncGenerator
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

from app.core.config import validate_database_target
from app.db.config import db_settings

logger = logging.getLogger(__name__)


class MongoManager:
    """Holds shared PyMongo Async client and database handles across application lifecycle."""

    def __init__(self) -> None:
        self.client: AsyncMongoClient | None = None
        self.database_name: str = db_settings.DATABASE_NAME

    async def connect(self, uri: str | None = None, database_name: str | None = None) -> AsyncDatabase:
        target_uri = db_settings.MONGODB_URI if uri is None else uri
        self.database_name = db_settings.DATABASE_NAME if database_name is None else database_name
        validate_database_target(db_settings.APP_ENV, self.database_name)

        if self.client is None:
            self.client = AsyncMongoClient(
                target_uri,
                minPoolSize=db_settings.MONGODB_MIN_POOL_SIZE,
                maxPoolSize=db_settings.MONGODB_MAX_POOL_SIZE,
                serverSelectionTimeoutMS=db_settings.MONGODB_SERVER_SELECTION_TIMEOUT_MS,
                tz_aware=True,
            )
            logger.info("Initialized PyMongo AsyncMongoClient for database '%s'.", self.database_name)

        return self.client[self.database_name]

    def get_database_sync_handle(self) -> AsyncDatabase:
        """Return AsyncDatabase handle, lazily constructing AsyncMongoClient if not yet started."""
        validate_database_target(db_settings.APP_ENV, self.database_name)
        if self.client is None:
            self.client = AsyncMongoClient(
                db_settings.MONGODB_URI,
                minPoolSize=db_settings.MONGODB_MIN_POOL_SIZE,
                maxPoolSize=db_settings.MONGODB_MAX_POOL_SIZE,
                serverSelectionTimeoutMS=db_settings.MONGODB_SERVER_SELECTION_TIMEOUT_MS,
                tz_aware=True,
            )
        return self.client[self.database_name]

    async def close(self) -> None:
        if self.client is not None:
            await self.client.close()
            self.client = None
            logger.info("Closed MongoDB PyMongo Async client cleanly.")

    async def health_check(self) -> tuple[bool, str]:
        try:
            db = await self.connect()
            await db.command("ping")
            return True, f"mongodb_connected:{self.database_name}"
        except PyMongoError as exc:
            error_type = type(exc).__name__
            logger.warning("MongoDB health check failed (%s).", error_type)
            return False, _health_error_detail(error_type)
        except Exception as exc:  # pragma: no cover - defensive runtime protection
            error_type = type(exc).__name__
            logger.warning("Unexpected MongoDB health check error (%s).", error_type)
            return False, _health_error_detail(error_type)


def _health_error_detail(error_type: str) -> str:
    return (
        f"mongodb_unavailable: MongoDB ping failed ({error_type}). "
        "Check the Atlas Network Access IP allow-list, database user permissions, "
        "and MONGODB_URI configuration."
    )


mongo_manager = MongoManager()


async def connect_to_mongo(uri: str | None = None, database_name: str | None = None) -> AsyncDatabase:
    return await mongo_manager.connect(uri=uri, database_name=database_name)


async def close_mongo_connection() -> None:
    await mongo_manager.close()


async def check_database_health() -> tuple[bool, str]:
    return await mongo_manager.health_check()


async def get_db() -> AsyncGenerator[AsyncDatabase, None]:
    """Yield the configured PyMongo AsyncDatabase handle per FastAPI request."""
    yield mongo_manager.get_database_sync_handle()
