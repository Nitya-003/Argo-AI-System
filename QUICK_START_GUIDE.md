# ARGO AI SYSTEM — Quick Start Guide

Get the full-stack **ARGO AI SYSTEM** (React 19 UI + FastAPI REST API + SQLite WAL Database + scikit-learn Ocean ML) running in minutes.

---

## Option A: Run with Docker Compose (Fastest)

```bash
cp .env.example .env
# In .env, set a strong JWT_SECRET_KEY if deploying beyond local development
docker compose up -d --build
```

Once healthy:
- **Web Application (React + Nginx)**: `http://localhost:3000`
- **FastAPI Backend Readiness Check**: `http://localhost:8000/api/v1/health/ready`
- **Swagger API Docs** *(dev/test only)*: `http://localhost:8000/docs`

Stop containers while preserving SQLite data volume `argo_data`:

```bash
docker compose down
```

---

## Option B: Run Locally (Without Docker)

### 1. Prepare Python Environment & Database

**Windows PowerShell:**
```powershell
python -m venv argo_env
.\argo_env\Scripts\Activate.ps1
pip install -r backend\requirements.txt

# Copy environment template and initialize SQLite schema (data/argo_system.db)
Copy-Item .env.example .env
.\argo_env\Scripts\alembic.exe upgrade head
```

**Linux / macOS:**
```bash
python3 -m venv argo_env
source argo_env/bin/activate
pip install -r backend/requirements.txt

cp .env.example .env
alembic upgrade head
```

### 2. Start the FastAPI Backend (`port 8000`)

```powershell
# Windows PowerShell
.\argo_env\Scripts\uvicorn.exe backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Verify readiness: `http://127.0.0.1:8000/api/v1/health/ready` should return `{"status": "ready", "database": "connected"}`.

### 3. Start the React + Vite Frontend (`port 5173`)

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Vite serves the frontend at **`http://localhost:5173`** and automatically proxies `/api/*` requests to `http://127.0.0.1:8000`.

---

## First-Run Walkthrough

1. **Opening Experience & Homepage (`/`)**:
   - Load `http://localhost:5173/` (or `http://localhost:3000/` in Docker) to experience the sky-blue animated ocean sailboat intro transitioning into the landing page.
   - Public metrics (`QC-Clean Training Rows`, `CTD Temp R²`) load dynamically from `GET /api/v1/ml/model-info`.
2. **Register & Sign In (`/register`, `/login`)**:
   - Create an account (password requires 8+ characters with uppercase, lowercase, digit, and special character).
   - Sign-in stores rotating JWT/session credentials backed by `user_sessions` in SQLite.
3. **Register Floats & Ingest Data (`/floats`, `/analytics`)**:
   - Register a float in **Floats & Proximity** (`/floats`) or upload an official ARGO `.nc` file in **Profiles & NetCDF** (`/analytics`).
   - Run Haversine proximity searches, BGC Pearson correlations, or formula-safe CSV exports.
4. **Live Recharts AI Dashboard (`/dashboard`)**:
   - Inspect **Observed vs. ML Predicted CTD Profiles** (`ComposedChart`), **IsolationForest Anomaly Score vs. ΔT** (`ScatterChart`), **Real-Time Vertical CTD Forecasts**, and **Depth-Zone Model Evaluation** (`BarChart`).
5. **Natural-Language Queries & On-Demand ML (`/ai-lab`)**:
   - Ask questions such as `"Show shallow temperature and salinity profiles in the Indian Ocean"`, inspect the generated parameterized SQL query, or test coordinate forecasts and point anomaly detection.

---

## Verify Installation with Automated Tests

```powershell
# Backend API, SQLite/Alembic, ML, and Security tests (14 tests)
.\argo_env\Scripts\python.exe -m pytest -v tests/test_backend_api.py tests/test_ml_module.py tests/test_security.py

# Frontend React Vitest tests (12 tests) & TypeScript production build
cd frontend
npm test
npm run build
```

---

## Further Documentation

- **[README.md](README.md)** — Full setup, architecture, Docker, and endpoint table
- **[SYSTEM_OVERVIEW.md](SYSTEM_OVERVIEW.md)** — Technical architecture and normalized data flows
- **[COMPLETE_SOLUTION_GUIDE.md](COMPLETE_SOLUTION_GUIDE.md)** — End-to-end engineering reference
- **[GPT_SETUP_GUIDE.md](GPT_SETUP_GUIDE.md)** — Optional OpenAI LLM synthesis setup for NL queries
- **[ml/MODEL_CARD.md](ml/MODEL_CARD.md)** — ML training dataset, evaluation metrics, and limitations
