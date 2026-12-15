# ReMatriX AI - MongoDB Database Layer

This directory provides MongoDB container initialization scripts and schema documentation separate from FastAPI application logic.

## Contents
- `init/01-mongo-indexes.js` — Executed by MongoDB Docker entrypoint (`mongo:8.0`) on first startup to pre-create collections and unique/compound/TTL indexes in the configured database.

## Runtime Index & Reference Bootstrap
When FastAPI starts (`backend/app/main.py` lifespan), `init_database()` automatically verifies connectivity via `AsyncMongoClient`, creates all required indexes idempotently via `backend/app/db/init_db.py`, and seeds the documented demonstration `price_references` catalog and managed category catalog if empty.

The application database is MongoDB; there are no PostgreSQL migrations. Back up production before deploying index changes. Development uses `rematrix_ai_dev`, automated tests use only `rematrix_ai_test`, and production uses `rematrix_ai`. Both initializers require explicit production configuration and reject production targets for non-production environments.

The test fixtures check that the configured server has a writable primary, then create and drop only `rematrix_ai_test`. Prefer a dedicated disposable test cluster/URI with permissions limited to that database. Never run test cleanup with production credentials.
