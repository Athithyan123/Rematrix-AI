# ReMatriX AI

**An Intelligent Framework for Electronic Component Identification, Reusability Assessment and Recovery Optimization**

ReMatriX AI is a modular full-stack and machine learning platform designed to inspect electronic waste (e-waste) printed circuit boards (PCBs), assess component condition and reusability with Explainable AI (SHAP & LIME), estimate Reuse/Repair/Material recovery value, and manage e-waste collection and verified recycling.

---

## Architecture Overview

- `frontend/` — **React.js + Vite + Tailwind CSS + Axios + Recharts + Lucide React** web interface with JWT interceptors, protected role portals, and unified REST service modules.
- `backend/` — **Python FastAPI + PyMongo Async + Pydantic v2 + PyJWT + bcrypt** asynchronous REST API server powered by MongoDB.
- `database/` — **MongoDB** initialization script (`database/init/01-mongo-indexes.js`) and index documentation paired with `backend/app/db/` connection/index management.
- `ai_engine/` — Standalone **Python AI/ML package** encapsulating **OpenCV**, **YOLO**, **PyTorch**, **Scikit-learn**, **XGBoost**, **SHAP**, and **LIME** for component detection, condition assessment, recovery valuation, and explainable pathway recommendations.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React.js 19, Vite 8, Tailwind CSS v4, JavaScript (ES Modules), Axios, React Router, Recharts, Lucide React |
| **Backend** | Python 3.10–3.14, FastAPI, Uvicorn, Pydantic v2, PyJWT, bcrypt |
| **Database** | MongoDB 8.0+ / MongoDB Atlas (`pymongo` AsyncMongoClient + `dnspython`) |
| **AI / ML** | Python, PyTorch, Ultralytics YOLO, OpenCV, Scikit-learn, XGBoost, SHAP, LIME |

---

## Quick Start & Installation

### 1. Environment Variables
Copy the environment templates before running backend and frontend services:
```bash
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Required MongoDB & Auth variables (`backend/.env`):
```env
MONGODB_URI=mongodb://127.0.0.1:27017
DATABASE_NAME=rematrix_ai_dev
JWT_SECRET=your_secure_secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```
*(For MongoDB Atlas, replace `MONGODB_URI` with your `mongodb+srv://...` connection string.)*

### 2. Start MongoDB
- **Local MongoDB**: Ensure the local `MongoDB` service is running on `127.0.0.1:27017`. Development uses `rematrix_ai_dev`; never point it at the production database.
- **Or Docker Compose**:
  ```bash
  docker compose up -d mongodb
  ```

### 3. Backend Setup (`backend/`)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- Swagger API Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/api/health`

#### Optional AI-enabled backend runtime

The default backend requirements intentionally omit large ML packages. To run the
PCB detector, use a separate Python 3.11 environment rather than modifying the
existing backend virtual environment:

```powershell
cd backend
py -3.11 -m venv .venv-ai
.\.venv-ai\Scripts\Activate.ps1
python -m pip install torch==2.6.0+cpu torchvision==0.21.0+cpu `
  --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-ai.txt
```

Place the shared `pcb_yolo_best.pt` and `pcb_yolo_best.metadata.json` files in
`ai_engine/weights/`. The backend verifies the checkpoint checksum and native
class order before displaying the recorded validation/test metrics. Start the
API from `backend/` with:

```powershell
.\.venv-ai\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The promoted detector has eight native SMD classes; it does not change the
application's ten-class taxonomy. Component detections are visual labels only
and do not verify electrical operation, condition, reusability, or value.

Optional: Provision an Administrator account:
```bash
python scripts/create_admin.py --email admin@rematrix.org --name "Platform Admin" --mobile "+15550101000"
```

### 4. Frontend Setup (`frontend/`)
```bash
cd frontend
npm install
npm run dev
```
- Application URL: `http://localhost:5173`
- Production Build: `npm run build`

---

## MongoDB Collections & Indexes

1. `users` — Authentication accounts & roles (unique index on `email`).
2. `customer_profiles` — Customer profile details (`user_id` unique ref, `email` unique).
3. `uploaded_images` — Uploaded image metadata (`owner_id + created_at`, `board_type`, `status`).
4. `analyses` — PCB analysis jobs & summaries (`image_id` unique ref, `owner_id + created_at`).
5. `detected_components` — Identified electronic components (`analysis_id`, `owner_id`, `category`).
6. `condition_assessments` — Component condition & verification outcomes (`owner_id`, `component_id`).
7. `reusability_predictions` — Reusability scores, dispositions & SHAP/LIME (`component_id`, `analysis_id`, `owner_id`).
8. `recovery_estimations` — Reuse/Repair/Material recovery valuations + `price_references` (`owner_id`, `component_id`, `analysis_id`).
9. `ai_recommendations` — 4-class recommendations with SHAP & LIME (`owner_id`, `analysis_id`, `recommended_pathway`).
10. `recyclers` — Verified & pending recycler profiles (`user_id` unique sparse ref, `verification_status`, `accepted_categories`).
11. `recovery_history` — Paginated audit timeline (`owner_id + created_at`).
12. `collection_requests` — Customer pickup requests and verified-agent assignments.
13. `delivery_requests` — Recycler delivery requests and delivery status history.
14. `admin_categories` — Administrator-managed e-waste and component catalogs.
15. `notifications` — User alerts (`user_id + created_at`).

---

## Integrated REST Endpoints (`/api`)

| Module | Method & Path | Description |
| :--- | :--- | :--- |
| **Health** | `GET /api/health` | Verifies API, MongoDB PyMongo Async connectivity & AI mode |
| **Auth** | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` | Registration, JWT login, current profile (plus `/register/customer\|agent\|recycler`, `/logout`, `/refresh`, `/verify-email`, `/forgot-password`, `/reset-password`) |
| **Dashboard** | `GET /api/dashboard/summary`, `GET /api/dashboard/recent-activity` | Customer KPI metrics, charts, recent activity & notifications |
| **Uploads** | `POST /api/uploads`, `GET /api/uploads`, `GET /api/uploads/{image_id}` | Upload & validate PNG/JPG/WEBP images, paginated retrieval |
| **Analysis** | `POST /api/analysis/{image_id}`, `GET /api/analysis/{analysis_id}` | Run YOLO/PyTorch/OpenCV inference or return honest pending-model state |
| **Components** | `GET /api/components/{analysis_id}` | Identified components, bboxes, confidences & scores |
| **Condition** | `POST /api/assessment/{component_id}`, `GET /api/assessment/{component_id}` | Assess visual vs electrical condition (`+ /api/assessments/*`) |
| **Reusability** | `POST /api/reusability/{component_id}`, `GET /api/reusability/{component_id}` | Predict reusability score & disposition with SHAP/LIME |
| **Valuation** | `POST /api/recovery/estimate/{component_id}`, `GET /api/recovery/{analysis_id}` | Compute Reuse/Repair/Material estimates (`+ /api/valuation/*`) |
| **XAI Recs** | `POST /api/recommendations/{analysis_id}`, `GET /api/recommendations/{analysis_id}` | Reuse/Repair/Refurbishment/Recycling + SHAP/LIME (`+ /api/recommendations/predict`) |
| **Recyclers** | `GET /api/recyclers`, `GET /api/recyclers/{recycler_id}` | Searchable, paginated verified recyclers |
| **History & reports** | `GET /api/analysis-history`, `GET /api/analysis-history/{analysis_id}`, `GET /api/analysis-history/{analysis_id}/report.pdf` | Owner-scoped analysis history, complete authorized records, uploaded image, and PDF reports |
| **Administrator** | `/api/v1/portal/admin/*` | Role-protected metrics, analytics, account and partner management, collections, categories, AI statistics, settings, and PDF reports |

## Testing

Use an isolated MongoDB test deployment and test credentials. The backend integration fixtures create and drop uniquely named `rematrix_test_*` databases, so do not point them at production:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest tests -q
```

Frontend checks:

```powershell
cd frontend
npm ci
npm run lint
npm run build
```

The optional live HTTP workflow in `frontend/tests/apiIntegration.test.mjs` creates accounts, uploads, and analysis records. Run it only against a disposable database:

```powershell
$env:API_BASE_URL = "http://127.0.0.1:8000/api"
node tests/apiIntegration.test.mjs
```

## Deployment and database operations

This repository uses **MongoDB**, not PostgreSQL; PostgreSQL migrations or operations are not provided. MongoDB indexes and the starter reference/category catalogs are initialized idempotently by `backend/app/db/init_db.py` when the API starts. `database/init/01-mongo-indexes.js` bootstraps collections and indexes for a new MongoDB container. There is no separate SQL migration history; back up production data before deploying changes that alter indexes or stored-document shapes.

1. Provision MongoDB 8 or a MongoDB Atlas cluster. Create a least-privilege application user, allow only the backend network, and keep `rematrix_ai_dev`, `rematrix_ai_test`, and production `rematrix_ai` separate.
2. Configure `backend/.env` from `backend/.env.example`. For production, explicitly set `APP_ENV=production` and `DATABASE_NAME=rematrix_ai`, a unique random `JWT_SECRET` (at least 32 characters), `DEBUG=false`, and exact HTTPS frontend origins in `BACKEND_CORS_ORIGINS`. Non-production environments are blocked from selecting `rematrix_ai`. Never deploy example credentials or commit `.env` files.
3. Uploaded image bytes, verification documents, and assessments currently use local filesystem paths; MongoDB stores their metadata and ownership, not the bytes. Mount durable, backed-up storage at the configured directories and preserve those paths across restarts. This is a single shared-filesystem design, not multi-replica shared storage. For multi-replica deployment, migrate files to a private S3-compatible object store behind a storage adapter while retaining MongoDB ownership, checksum, MIME type, and object-key metadata; maintain reads of legacy filesystem paths during migration. Configure TLS termination and request-size limits at the reverse proxy as well as in the application.
4. Install backend requirements and run behind a production ASGI process manager/reverse proxy:

   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

5. Set `VITE_API_BASE_URL` in `frontend/.env` to the HTTPS API base URL, then build and deploy `frontend/dist` to a static host configured with SPA fallback:

   ```powershell
   cd frontend
   npm ci
   npm run lint
   npm run build
   ```

6. Confirm `GET /api/health`, then review the generated OpenAPI reference at `/docs` (or `/redoc`) from an authorized deployment network. Restrict or disable public API documentation if required by deployment policy.

The checkpoint binary is intentionally excluded from Git. Share it with the
matching `pcb_yolo_best.metadata.json` and `MODEL_CARD.md`; do not commit the
binary or overwrite training artifacts. If either the checkpoint or compatible
inference dependencies are missing, the API reports AI detection as unavailable
rather than claiming successful inference. Use only a disposable local
`rematrix_ai_test` database for the opt-in real-model integration test; never
point that test at production MongoDB.
