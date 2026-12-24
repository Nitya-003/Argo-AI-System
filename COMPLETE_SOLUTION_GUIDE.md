# ARGO AI SYSTEM — Complete Architecture & Implementation Guide

## Overview

**ARGO AI SYSTEM** delivers an end-to-end oceanographic data platform uniting automated NetCDF ingestion, normalized relational storage in SQLite, JWT/RBAC security, natural-language-to-SQL analytics, deterministic machine-learning inference, and a modern Recharts React dashboard—packaged for local execution or Docker Compose deployment.

---

## Implemented Modules & Capabilities

### 1. Opening Experience, UI & Visualizations (`frontend/src/`)
- **Animated Boat Opening & Sky-Blue Landing Page**:
  - `components/BoatIntroOverlay.tsx` renders sky-blue animated ocean waves, drifting clouds, sunlight glow, and a floating sailboat transitioning cleanly into `pages/HomePage.tsx`.
  - Honors `prefers-reduced-motion`, allows skipping (`Enter Observatory`) or replaying (`Replay Voyage`), and uses route code-splitting (`React.lazy` + Vite `manualChunks`) so initial bundle load stays responsive (`~294 kB` entry JS).
- **Dashboard & Recharts AI Integration**:
  - `pages/DashboardPage.tsx` and `components/DashboardMLCharts.tsx` integrate live backend metrics and Recharts plots:
    - **SQLite Observed vs. ML Predicted CTD Profile (`ComposedChart`)** with Temperature (°C) / Salinity (PSU) mode switch and live DB RMSE stats
    - **IsolationForest Anomaly Score vs. `ΔT` (`ScatterChart`)** separating `Normal` and `Anomaly` observations with boundary reference line
    - **Real-Time Vertical CTD Forecast (`ComposedChart` via `POST /api/v1/ml/predict`)** across `10–2000 dbar`
    - **Model Evaluation by Depth Zone (`BarChart` via `GET /api/v1/ml/model-info`)** (`Surface 0–100`, `Thermocline 100–500`, `Deep 500+`)
  - Displays loading skeletons, explicit error banners, and empty states when SQLite has no profile records yet.
- **Workspace Modules**:
  - `pages/FloatsPage.tsx`: Float registration, ocean filter, Haversine nearby float search & drift ETA, trajectory history, analyst/admin deletion.
  - `pages/AnalyticsPage.tsx`: Individual depth measurement insertion, profile filtering, BGC Pearson correlations, CSV export, and `.nc` NetCDF ingestion.
  - `pages/AILabPage.tsx`: Natural-language query explorer (`queryService.analyzeQuery`), query audit log table, multi-depth CTD predictor, anomaly screening, and documented model limitations.

### 2. FastAPI REST Backend (`backend/`)
- **Modular Structure**: `api/v1/` (routers), `schemas/` (Pydantic v2 contracts), `services/` (business logic), `models/` (SQLAlchemy 2.0 ORM), `auth/` (security & dependencies), `core/` (config, logging, rate limiting, security headers, exceptions), `utils/` (`geo.py`).
- **API Endpoint Summary**:
  - **Health**: `GET /api/v1/health`, `GET /api/v1/health/ready`
  - **Auth & RBAC**: `POST /api/v1/auth/register`, `login`, `token`, `refresh`, `logout`, `logout-all`; `GET /auth/me`, `sessions`, `users`; `PATCH /auth/users/{id}/role`
  - **Floats & Trajectories**: `GET/POST /api/v1/floats`, `GET /floats/nearby`, `GET/PATCH/DELETE /floats/{platform}`, `GET/POST /floats/{platform}/trajectories`
  - **Profiles, BGC & Export**: `GET/POST /api/v1/profiles`, `GET /profiles/stats`, `/bgc-comparison`, `/export`
  - **Ingestion**: `POST /api/v1/ingestion/netcdf`, `GET /api/v1/ingestion/jobs`
  - **Queries**: `POST /api/v1/queries/analyze`, `GET /api/v1/queries/history`
  - **AI / ML**: `GET /api/v1/ml/model-info`, `POST /api/v1/ml/predict`, `POST /api/v1/ml/detect-anomaly`, `GET /api/v1/ml/dashboard-analysis`

### 3. Normalized SQLite Database & Alembic Migrations (`alembic/`, `backend/db/`)
- **Database Configuration**: SQLite (`sqlite:///./data/argo_system.db`) managed with `PRAGMA foreign_keys=ON`, `PRAGMA journal_mode=WAL`, and `PRAGMA busy_timeout=5000`.
- **Alembic History**:
  - `f62eef281b1d_initial_normalized_argo_schema.py`: `data_centers`, `users`, `argo_floats`, `ingestion_jobs`, `query_logs`, `argo_cycles`, `argo_trajectories`, `argo_profiles` with check constraints, foreign keys, cascades, and composite indexes.
  - `a1b2c3d4e5f6_add_user_sessions_table.py`: `user_sessions` tracking `jti`, SHA-256 `refresh_token_hash`, `ip_address`, `user_agent`, expiry, and revocation.

### 4. Security Architecture (`backend/core/security_middleware.py`, `backend/auth/`)
- **Authentication & Passwords**: PBKDF2-HMAC-SHA256 (`600,000` iterations), enforced password strength on registration, HS256 JWT with required claims (`exp`, `iat`, `sub`, `jti`), and rotating refresh sessions.
- **Authorization**: Every data, analytics, ingestion, query, and inference route requires an active authenticated user (`get_current_active_user`); float deletion requires `analyst`/`admin`; user management requires `admin`.
- **Edge & Input Protection**:
  - `RateLimitMiddleware`: Sliding-window limits on auth (`20/min`), compute/ML/export (`60/min`), and general API (`180/min`) returning `429` + `Retry-After`.
  - `SecurityHeadersMiddleware`: `nosniff`, `DENY` framing, `Referrer-Policy`, `CSP`, `no-store` cache control on `/auth` and exports, `HSTS` in production.
  - Hardened CORS (`CORSMiddleware` rejecting `*` with credentials), NetCDF filename sanitization + 25 MB limit + magic-byte checks, CSV formula neutralization (`=`, `+`, `-`, `@`), and sanitized validation error responses that never echo passwords.

### 5. Real Oceanographic AI / ML Module (`ml/`)
- Trained on `421,578` QC-clean (`1/2`) rows from `497,128` real 2024 Indian Ocean IFREMER ERDDAP observations (`25°S–25°N`, `45°E–105°E`, `0–2,000 dbar`) split strictly by float (`GroupShuffleSplit`).
- **CTD Regressor (`ctd_regressor.joblib`)**: `MultiOutputRegressor(HistGradientBoostingRegressor)` achieving `0.7749 °C` RMSE (`R² = 0.9870`) and `0.1539 PSU` RMSE (`R² = 0.9139`) on `87,449` unseen test rows.
- **Anomaly Detector (`anomaly_detector.joblib`)**: `StandardScaler + IsolationForest` trained with 5-fold out-of-fold CTD residuals achieving `0.7488` ROC-AUC against real QC `3/4` flags and `97.88%` specificity on normal test data.
- Full model metrics, domain boundaries, and limitations are documented in [ml/MODEL_CARD.md](ml/MODEL_CARD.md).

### 6. Deployment & Verification (`docker-compose.yml`, `tests/`, `frontend/src/__tests__/`)
- **Docker Compose**: Builds and links `backend` (`backend/Dockerfile` + `backend/entrypoint.sh` running `alembic upgrade head` against SQLite volume `argo_data`) and `frontend` (`frontend/Dockerfile` + `frontend/nginx.conf` proxying `/api/`).
- **Automated Testing**:
  - **Backend Pytest (`14` tests)**: `tests/test_backend_api.py`, `tests/test_ml_module.py`, `tests/test_security.py`.
  - **Frontend Vitest (`12` tests across `5` files)**: `home.test.tsx`, `auth.test.tsx`, `dashboard.test.tsx`, `workspace.test.tsx`, `http_client.test.ts`.

---

## Quick Verification Commands

```powershell
# Migrate SQLite schema & run backend tests
.\argo_env\Scripts\alembic.exe upgrade head
.\argo_env\Scripts\python.exe -m pytest -v tests/test_backend_api.py tests/test_ml_module.py tests/test_security.py

# Run React unit/integration tests and TypeScript/Vite build
cd frontend
npm test
npm run build
```

See [QUICK_START_GUIDE.md](QUICK_START_GUIDE.md) for local startup steps and [README.md](README.md) for Docker Compose deployment commands.
