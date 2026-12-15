import asyncio

import pytest
from pymongo import AsyncMongoClient

from app.core.config import (
    DEVELOPMENT_DATABASE_NAME,
    PRODUCTION_DATABASE_NAME,
    TEST_DATABASE_NAME,
    settings,
    validate_database_target,
)
from app.db.init_db import ensure_indexes
from tests.mongo_test_utils import mongo_test_context


def test_database_targets_are_isolated_by_environment():
    validate_database_target("development", DEVELOPMENT_DATABASE_NAME)
    validate_database_target("test", TEST_DATABASE_NAME)
    validate_database_target("production", PRODUCTION_DATABASE_NAME)

    with pytest.raises(RuntimeError, match="Development must"):
        validate_database_target("development", PRODUCTION_DATABASE_NAME)
    with pytest.raises(RuntimeError, match="Tests must"):
        validate_database_target("test", DEVELOPMENT_DATABASE_NAME)
    with pytest.raises(RuntimeError, match="Unsupported environments"):
        validate_database_target("staging", TEST_DATABASE_NAME)


def test_database_indexes_initialize_idempotently(tmp_path):
    with mongo_test_context(tmp_path, "indexes") as (_client, mongo_db):
        async def initialize_twice():
            mongo_client = AsyncMongoClient(settings.MONGODB_TEST_URI or settings.MONGODB_URI)
            try:
                await ensure_indexes(mongo_client[TEST_DATABASE_NAME])
                await ensure_indexes(mongo_client[TEST_DATABASE_NAME])
            finally:
                await mongo_client.close()

        asyncio.run(initialize_twice())

        collection_indexes = mongo_db["collection_requests"].index_information()
        assert "idx_collections_agent_status" in collection_indexes
        assert mongo_db["password_reset_tokens"].index_information()["ttl_reset_tokens"][
            "expireAfterSeconds"
        ] == 0
        assert mongo_db["verification_tokens"].index_information()["ttl_verif_tokens"][
            "expireAfterSeconds"
        ] == 0
