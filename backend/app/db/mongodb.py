"""Centralized PyMongo Async MongoDB connection manager, dependency provider, and health diagnostics."""

import logging
from typing import AsyncGenerator
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

from app.db.config import db_settings

logger = logging.getLogger(__name__)


class MongoManager:
    """Holds shared PyMongo Async client and database handles across application lifecycle."""

    def __init__(self) -> None:
        self.client: AsyncMongoClient | None = None
        self.database_name: str = db_settings.DATABASE_NAME

    async def connect(self, uri: str | None = None, database_name: str | None = None) -> AsyncDatabase:
        target_uri = uri or db_settings.MONGODB_URI
        self.database_name = database_name or db_settings.DATABASE_NAME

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
            logger.warning("MongoDB health check failed: %s", exc)
            return False, f"mongodb_unavailable: {exc}"
        except Exception as exc:  # pragma: no cover - defensive runtime protection
            logger.warning("Unexpected MongoDB health check error: %s", exc)
            return False, str(exc)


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
