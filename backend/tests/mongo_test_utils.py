"""Shared isolated MongoDB test database utilities for Pytest integration suites."""

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from bson import ObjectId
from fastapi.testclient import TestClient
from pymongo import MongoClient

from app.core.config import TEST_DATABASE_NAME, settings, validate_database_target
from app.core.security import hash_password
from app.db.config import db_settings
from app.db.mongodb import mongo_manager
from app.main import app as fastapi_app
from app.services.notification_service import notification_service


@contextmanager
def mongo_test_context(tmp_path: Path, _suite_tag: str):
    """Run FastAPI TestClient against an isolated real MongoDB test database."""
    if settings.APP_ENV.strip().lower() != "test":
        raise RuntimeError("MongoDB integration tests require APP_ENV=test.")

    test_db_name = settings.DATABASE_NAME
    validate_database_target(settings.APP_ENV, test_db_name)
    if test_db_name != TEST_DATABASE_NAME:
        raise RuntimeError("MongoDB integration tests may only use rematrix_ai_test.")

    test_uri = settings.MONGODB_TEST_URI or settings.MONGODB_URI
    sync_client = MongoClient(test_uri, serverSelectionTimeoutMS=5000)
    orig_db_name = db_settings.DATABASE_NAME
    orig_settings_db = settings.DATABASE_NAME
    orig_uri = db_settings.MONGODB_URI
    orig_manager_db = mongo_manager.database_name
    orig_uploads = settings.UPLOAD_DIR
    orig_docs = settings.AUTH_DOCUMENTS_DIR
    orig_assess = settings.ASSESSMENT_DIR
    orig_max_mb = settings.MAX_UPLOAD_SIZE_MB
    database_prepared = False
    try:
        hello = sync_client.admin.command({"hello": 1})
        if not hello.get("isWritablePrimary", hello.get("ismaster", False)):
            raise RuntimeError("The configured MongoDB test target has no writable primary.")

        sync_client.drop_database(test_db_name)
        database_prepared = True
        db_settings.MONGODB_URI = test_uri
        settings.MONGODB_URI = test_uri
        db_settings.DATABASE_NAME = test_db_name
        settings.DATABASE_NAME = test_db_name
        mongo_manager.database_name = test_db_name
        mongo_manager.client = None
        settings.UPLOAD_DIR = tmp_path / "pcb_scans"
        settings.AUTH_DOCUMENTS_DIR = tmp_path / "verification_docs"
        settings.ASSESSMENT_DIR = tmp_path / "assessments"
        notification_service.clear_outbox()

        with TestClient(fastapi_app) as client:
            yield client, sync_client[test_db_name]
    finally:
        fastapi_app.dependency_overrides.clear()
        db_settings.MONGODB_URI = orig_uri
        settings.MONGODB_URI = orig_uri
        db_settings.DATABASE_NAME = orig_db_name
        settings.DATABASE_NAME = orig_settings_db
        mongo_manager.database_name = orig_manager_db
        mongo_manager.client = None
        settings.UPLOAD_DIR = orig_uploads
        settings.AUTH_DOCUMENTS_DIR = orig_docs
        settings.ASSESSMENT_DIR = orig_assess
        settings.MAX_UPLOAD_SIZE_MB = orig_max_mb
        try:
            if database_prepared:
                sync_client.drop_database(test_db_name)
        finally:
            sync_client.close()


def insert_test_admin(mongo_db, email: str, password: str) -> ObjectId:
    now = datetime.now(timezone.utc)
    doc_id = ObjectId()
    mongo_db["users"].insert_one(
        {
            "_id": doc_id,
            "email": email.strip().lower(),
            "full_name": "Test Administrator",
            "mobile_number": "+15550009999",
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
    return doc_id
