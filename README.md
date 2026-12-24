# ARGO AI SYSTEM

Full-stack oceanography intelligence platform for **Indian Ocean ARGO autonomous float telemetry**, **NetCDF (`.nc`) data ingestion**, **SQLite relational analytics**, **Natural-Language-to-SQL querying**, and **deterministic AI/ML CTD forecasting & anomaly detection**.

---

## Architecture Overview

| Layer | Technology | Purpose |
|---|---|---|
| **Frontend (`frontend/`)** | React 19, TypeScript, Vite 6, Axios, Recharts, Framer Motion | Sky-blue & white web UI with animated ocean boat opening intro, JWT/session auth, interactive Recharts CTD/anomaly visualizations, NetCDF ingestion, and RBAC dashboard |
| **Reverse Proxy (Docker)** | Nginx (`frontend/nginx.conf`) | Serves built SPA assets and proxies `/api/` traffic to FastAPI (`backend:8000`) with 25 MB upload limit |
| **Backend API (`backend/`)** | Python 3.12+, FastAPI, Uvicorn, Pydantic v2, PyJWT | Modular REST APIs, PBKDF2-SHA256 + rotating refresh-token auth, RBAC, sliding-window rate limiting, HTTP security headers, and NetCDF parsing |
| **Database (`alembic/`, `backend/models/`)** | SQLite (WAL mode + FK enforcement), SQLAlchemy 2.0 ORM, Alembic | Normalized relational schema (`users`, `user_sessions`, `data_centers`, `argo_floats`, `argo_cycles`, `argo_profiles`, `argo_trajectories`, `ingestion_jobs`, `query_logs`) |
| **AI / ML Module (`ml/`)** | scikit-learn, pandas, joblib | Trained `MultiOutputRegressor(HistGradientBoostingRegressor)` subsurface CTD predictor + `IsolationForest` residual anomaly detector ([MODEL_CARD.md](ml/MODEL_CARD.md)) |

---

## Repository Layout

```text
├── alembic/                    # Alembic database migration scripts
│   └── versions/
├── alembic.ini                 # Alembic configuration (sqlite:///./data/argo_system.db)
├── backend/
│   ├── api/v1/                 # Auth, health, floats, profiles, queries, ingestion, ML endpoints
│   ├── auth/                   # PBKDF2 hashing, JWT tokens, active DB session & RBAC dependencies
│   ├── core/                   # Settings validation, logging, rate-limit & security-header middleware, safe errors
│   ├── db/                     # SQLAlchemy 2.0 SQLite engine (WAL mode & foreign keys) & session scope
│   ├── models/                 # Normalized ORM models (User, UserSession, ARGOFloat, ARGOCycle, ARGOProfile, ...)
│   ├── schemas/                # Strict Pydantic v2 request/response contracts
│   ├── services/               # Auth, float, profile/BGC, NL-to-SQL query, NetCDF ingestion services
│   ├── Dockerfile              # Non-root FastAPI + ML + Alembic container
│   ├── entrypoint.sh           # Runs Alembic SQLite migrations and launches Uvicorn
│   ├── main.py                 # FastAPI app factory & middleware stack
│   └── requirements.txt        # Lean runtime dependencies for FastAPI + ML container
├── frontend/
│   ├── src/
│   │   ├── api/                # Axios instance with 401 token-refresh + domain service modules
│   │   ├── components/         # BoatIntroOverlay, AppShell, ProtectedRoute, DashboardMLCharts (Recharts)
│   │   ├── context/            # AuthContext managing access/refresh tokens & sessions
│   │   ├── pages/              # HomePage, Login, Register, Dashboard, Floats, Analytics, AILab
│   │   └── __tests__/          # Vitest + React Testing Library component & Axios tests
│   ├── Dockerfile              # Multi-stage Node 22 build -> Nginx 1.27 Alpine runtime
│   └── nginx.conf              # SPA routing + `/api/` reverse proxy
├── ml/
│   ├── artifacts/              # Persisted `.joblib` models, `metrics_report.json`, `model_metadata.json`
│   ├── data_fetcher.py         # Real IFREMER ARGO ERDDAP Indian Ocean downloader
│   ├── preprocessing.py        # QC filtering (`1/2` clean, `3/4` anomaly eval) & feature engineering
│   ├── training.py             # Float-grouped train/test split & 5-fold out-of-fold residual training
│   ├── evaluation.py           # Overall & depth-zone RMSE/MAE/R² + anomaly ROC-AUC metrics
│   ├── prediction.py           # Deterministic predictor (`ARGOModelPredictor`)
│   ├── inference.py            # FastAPI `MLInferenceService` & live DB evaluation scoring
│   └── MODEL_CARD.md           # Model architecture, metrics, and documented limitations
├── tests/
│   ├── test_backend_api.py     # API, SQLite DB, NetCDF ingestion & Alembic migration tests
│   ├── test_ml_module.py       # ML preprocessing, deterministic inference & FastAPI ML endpoint tests
│   └── test_security.py        # Auth guards, RBAC, rate limiting, headers, upload & CSV injection tests
├── docker-compose.yml          # FastAPI SQLite Backend + Nginx Frontend stack
└── .env.example                # Environment template (copy to `.env`)
```

---

## 1. Prerequisites & Environment Setup

### Prerequisites
- **Docker Deployment**: Docker Engine 24+ and Docker Compose v2+
- **Local Development**:
  - Python `3.12+`
  - Node.js `20+` and npm

### Configure Environment Variables
Copy `.env.example` to `.env` before running locally or via Docker Compose:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Important variables in `.env`:
- `ENVIRONMENT`: `development`, `test`, `staging`, or `production`
- `DATABASE_URL`: SQLite SQLAlchemy URL (defaults to `sqlite:///./data/argo_system.db` locally and `sqlite:////app/data/argo_system.db` inside Docker)
- `JWT_SECRET_KEY`: Signing secret (`>= 32` chars; `staging` and `production` fail closed if left at the development placeholder)
- `CORS_ORIGINS`: JSON array of allowed origins (wildcard `"*"` is disallowed when credentials are enabled)
- `RATE_LIMIT_ENABLED`, `RATE_LIMIT_AUTH_PER_MINUTE`, `RATE_LIMIT_COMPUTE_PER_MINUTE`, `RATE_LIMIT_API_PER_MINUTE`
- `MAX_UPLOAD_SIZE_BYTES`: Maximum `.nc` upload size (default `26214400` / 25 MB)
- `OPENAI_API_KEY` *(optional)*: External LLM synthesis; query engine works deterministically without an API key

---

## 2. Quick Deployment with Docker Compose

`docker-compose.yml` orchestrates two isolated services on `argo_network`:
1. **`backend`** (`backend/Dockerfile`) automatically running `alembic upgrade head` against SQLite inside persistent volume `argo_data:/app/data` (`backend/entrypoint.sh`) and probing `GET /api/v1/health/ready`.
2. **`frontend`** (`frontend/Dockerfile`) serving the compiled React + Vite app on Nginx (`http://localhost:3000` by default) and proxying `/api/` requests to `backend:8000`.

```bash
cp .env.example .env
# Edit .env with a strong JWT_SECRET_KEY for staging/production
docker compose up -d --build
docker compose ps
curl http://localhost:8000/api/v1/health/ready
```

Open **`http://localhost:3000`** in your browser. Interactive Swagger docs are available at **`http://localhost:8000/docs`** when `ENVIRONMENT` is `development`/`test` (automatically disabled in `staging`/`production`).

---

## 3. Local Development Setup (Without Docker)

### Backend & SQLite Setup

1. Create and activate a Python virtual environment, then install dependencies:

   **Windows PowerShell:**
   ```powershell
   python -m venv argo_env
   .\argo_env\Scripts\Activate.ps1
   pip install -r backend\requirements.txt
   ```

   **Linux / macOS:**
   ```bash
   python3 -m venv argo_env
   source argo_env/bin/activate
   pip install -r backend/requirements.txt
   ```

2. Initialize / upgrade the SQLite schema (`data/argo_system.db`) using Alembic:

   ```bash
   alembic upgrade head
   ```

3. Run the FastAPI server:

   ```bash
   uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
   ```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Vite runs at **`http://localhost:5173`** and automatically proxies `/api` requests to `http://127.0.0.1:8000` (`frontend/vite.config.ts`).

---

## 4. AI / ML Model Setup & Retraining

Pre-trained production artifacts are already included under `ml/artifacts/`:
- `ml/artifacts/ctd_regressor.joblib` — `MultiOutputRegressor(HistGradientBoostingRegressor)` predicting subsurface `temperature` (°C) and `salinity` (PSU)
- `ml/artifacts/anomaly_detector.joblib` — `Pipeline(StandardScaler, IsolationForest)` trained on depth/CTD features + 5-fold out-of-fold residuals
- `ml/artifacts/metrics_report.json` & `ml/artifacts/model_metadata.json`

To re-fetch real Indian Ocean ARGO observations from IFREMER ERDDAP and retrain:

```bash
python -m ml.data_fetcher
python -m ml.training
```

See [ml/MODEL_CARD.md](ml/MODEL_CARD.md) for dataset statistics, depth-zone error metrics, and documented limitations.

---

## 5. Testing

### Backend Pytest Suite (API, SQLite/Alembic, ML & Security)

```powershell
.\argo_env\Scripts\python.exe -m pytest -v tests/test_backend_api.py tests/test_ml_module.py tests/test_security.py
```

### Frontend Tests & Production Build

```bash
cd frontend
npm test
npm run build
```

---

## 6. Documentation

- **[QUICK_START_GUIDE.md](QUICK_START_GUIDE.md)** — Fast local and Docker Compose startup steps & UI walkthrough
- **[SYSTEM_OVERVIEW.md](SYSTEM_OVERVIEW.md)** — Layered architecture, SQLite normalized schema, and data/security flows
- **[COMPLETE_SOLUTION_GUIDE.md](COMPLETE_SOLUTION_GUIDE.md)** — Full end-to-end engineering, security, ML, and testing reference
- **[GPT_SETUP_GUIDE.md](GPT_SETUP_GUIDE.md)** — Optional OpenAI LLM synthesis configuration for `POST /api/v1/queries/analyze`
- **[ml/MODEL_CARD.md](ml/MODEL_CARD.md)** — Oceanographic ML dataset provenance, unseen-float metrics, and documented limitations
