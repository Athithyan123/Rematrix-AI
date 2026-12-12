# ReMatriX AI - MongoDB Database Layer

This directory provides MongoDB container initialization scripts and schema documentation separate from FastAPI application logic.

## Contents
- `init/01-mongo-indexes.js` — Executed by MongoDB Docker entrypoint (`mongo:8.0`) on first startup to pre-create collections and unique/compound/TTL indexes in `circuitrevive_ai`.

## Runtime Index & Reference Bootstrap
When FastAPI starts (`backend/app/main.py` lifespan), `init_database()` automatically verifies connectivity via `AsyncMongoClient`, creates all required indexes idempotently via `backend/app/db/init_db.py`, and seeds the documented demonstration `price_references` catalog if empty.
