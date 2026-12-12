# ReMatriX AI - Backend API

Asynchronous FastAPI backend backed by **MongoDB** and **PyMongo Async (`AsyncMongoClient`)**.

## Key Directories
- `app/core/` — Application settings (`config.py`), JWT + bcrypt security (`security.py`), structured logging (`logging.py`).
- `app/db/` — MongoDB connection manager (`mongodb.py`), configuration (`config.py`), collection constants & ObjectId helpers (`collections.py`), index & catalog initializer (`init_db.py`).
- `app/models/` — Pydantic MongoDB document blueprints (`documents.py`).
- `app/schemas/` — Pydantic v2 request/response contracts with ObjectId string serialization.
- `app/services/` — Async business logic & `ai_service.py` adapter delegating ML/CV tasks to `ai_engine`.
- `app/api/` — Integrated REST endpoints (`/api/*` in `unified_endpoints.py` and `/api/v1/*` in `v1/router.py`).
- `tests/` — Real MongoDB Pytest suite running against isolated `rematrix_test_*` databases.
