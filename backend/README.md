# ReMatriX AI - Backend API

Asynchronous FastAPI backend backed by **MongoDB** and **PyMongo Async (`AsyncMongoClient`)**.

## Key Directories
- `app/core/` — Application settings (`config.py`), JWT + bcrypt security (`security.py`), structured logging (`logging.py`).
- `app/db/` — MongoDB connection manager (`mongodb.py`), configuration (`config.py`), collection constants & ObjectId helpers (`collections.py`), index & catalog initializer (`init_db.py`).
- `app/models/` — Pydantic MongoDB document blueprints (`documents.py`).
- `app/schemas/` — Pydantic v2 request/response contracts with ObjectId string serialization.
- `app/services/` — Async business logic, `ai_service.py` adapter delegating ML/CV tasks to `ai_engine`, and ReportLab PDF reports.
- `app/api/` — Integrated REST endpoints (`/api/*` in `unified_endpoints.py` and `/api/v1/*` in `v1/router.py`).
- `tests/` — Real MongoDB Pytest suite restricted to the dedicated `rematrix_ai_test` database.

## Recovery history and reports
- `GET /api/analysis-history` provides searchable, filterable, sortable, paginated analysis records with collection and recycler delivery status.
- `GET /api/analysis-history/{analysis_id}` returns the complete authorized analysis; `/image` serves its uploaded image and `/report.pdf` generates a downloadable PDF from persisted records.
- Customers are restricted to their own analysis records. Administrators can access history and reports through the administrator recovery-history tab.

## Administrator API
- Administrator operations are exposed under `/api/portal/admin/*` and `/api/v1/portal/admin/*`.
- Every administrative handler enforces the `administrator` role on the backend; the frontend route guard is not an authorization boundary.
- The APIs cover platform metrics and analytics, users and activation, verification, agent activity, pickup assignment, collection status, recycler and delivery management, managed categories, AI statistics, read-only settings, and PDF reports.
- OpenAPI documentation is generated at `/docs` and `/redoc`.

## Validation and deployment
- Install backend and development packages with `python -m pip install -r requirements.txt -r requirements-dev.txt`.
- Run integration tests with `APP_ENV=test`, `DATABASE_NAME=rematrix_ai_test`, and (if needed) `MONGODB_TEST_URI` pointing at a disposable, writable MongoDB test deployment. Fixtures verify a writable primary and refuse any database other than `rematrix_ai_test` before cleanup. Never use production credentials with permission to manage production data.
- MongoDB indexes and starter categories/prices are initialized idempotently at application startup. `database/init/01-mongo-indexes.js` provides first-container bootstrap; there is no PostgreSQL backend or SQL migration set.
- Development defaults to `rematrix_ai_dev`; tests require `rematrix_ai_test`; production requires `rematrix_ai`. Non-production startup is rejected if configured for `rematrix_ai`.
- The API stores uploaded image bytes on disk; MongoDB stores their metadata and owner references. Configure durable, backed-up storage for upload, verification, and assessment directories. This design requires shared storage for multiple API replicas. For multi-replica deployments, use a private S3-compatible backend with an adapter that preserves MongoDB metadata and continues reading legacy filesystem paths during migration.
- The live analysis API reports `MODEL_UNAVAILABLE` unless valid, compatible trained weights and inference dependencies are deployed. Do not treat confidence output as a substitute for labeled model evaluation.
