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
DATABASE_NAME=circuitrevive_ai
JWT_SECRET=your_secure_secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```
*(For MongoDB Atlas, replace `MONGODB_URI` with your `mongodb+srv://...` connection string.)*

### 2. Start MongoDB
- **Local MongoDB**: Ensure the local `MongoDB` service is running on `127.0.0.1:27017`.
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
11. `recovery_history` — Paginated audit timeline (`owner_id + created_at`) + `collection_requests`.
12. `notifications` — User alerts (`user_id + created_at`).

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
| **History** | `GET /api/history`, `GET /api/history/{analysis_id}` | Paginated, filterable user recovery history & analysis details |
