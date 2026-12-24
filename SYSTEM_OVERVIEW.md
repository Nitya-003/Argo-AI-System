# ARGO AI SYSTEM — Technical Overview

## 1. System Summary

**ARGO AI SYSTEM** is a decoupled full-stack oceanography intelligence platform for **Indian Ocean ARGO float telemetry**, **NetCDF (`.nc`) profile ingestion**, **natural-language SQL querying**, and **deterministic AI/ML CTD prediction and anomaly screening**.

The modern architecture replaces monolithic Streamlit prototypes with an independent **React 19 + TypeScript + Recharts** web client communicating over typed Axios REST services to a modular **FastAPI** backend, persisted in **WAL-enabled SQLite** via **SQLAlchemy 2.0 ORM** and **Alembic**, and paired with trained `scikit-learn` ocean models.

---

## 2. Layered Architecture

### 1. Frontend Layer (`frontend/src/`)
- **Visual System**: Cohesive sky-blue & white visual identity (`styles/theme.css`) with responsive grids, `prefers-reduced-motion` support, and route-level `React.lazy` code-splitting (`App.tsx`, `vite.config.ts`).
- **Opening Experience & Landing (`BoatIntroOverlay.tsx`, `HomePage.tsx`)**: Smooth ocean wave, drifting clouds, and floating research sailboat animation transitioning cleanly into `/` with live public model metrics from `GET /api/v1/ml/model-info`.
- **Authenticated Workspace**:
  - `DashboardPage.tsx` & `DashboardMLCharts.tsx`: Recharts visualizations (`ComposedChart`, `ScatterChart`, `BarChart`) driven dynamically by `GET /api/v1/ml/dashboard-analysis`, `POST /api/v1/ml/predict`, `GET /api/v1/profiles/stats`, `GET /api/v1/auth/sessions`, and `GET /api/v1/health/ready` (with loading skeletons, empty states, and zero fabricated statistics).
  - `FloatsPage.tsx`: Float registration, basin filtering, Haversine geodesic proximity & drift-ETA search, status updates, analyst/admin deletion, and trajectory tracking.
  - `AnalyticsPage.tsx`: Depth profile entry/filtering, BGC Pearson correlation matrix, formula-safe CSV export, and multipart `.nc` NetCDF ingestion with job history.
  - `AILabPage.tsx`: Natural-language ocean query runner + audit log history, multi-depth CTD forecasting, point anomaly screening, and model limitations card.
- **API Client (`frontend/src/api/`)**: `http.ts` configures Axios with `Bearer` token injection, single-flight `401` refresh via `POST /api/v1/auth/refresh`, and `ApiError` normalization across modular domain services (`authService.ts`, `argoService.ts`, `queryService.ts`, `mlService.ts`).

### 2. Backend Layer (`backend/`)
- **Application Factory (`backend/main.py`)**: FastAPI app factory configuring `CORSMiddleware` (explicit methods/headers, no wildcards), `SecurityHeadersMiddleware`, `RateLimitMiddleware`, `RequestLoggingMiddleware`, and structured exception handlers (`backend/core/exceptions.py`) with redacted validation errors.
- **Auth & RBAC (`backend/auth/`, `backend/services/auth_service.py`)**:
  - Password hashing using **PBKDF2-HMAC-SHA256 (`600,000` iterations)** and 16-byte salts.
  - Complex password validation (`>= 8` chars, upper, lower, digit, special char) on registration.
  - Stateful JWT (`HS256` with `sub`, `jti`, `iat`, `exp`) paired with SHA-256 hashed rotating refresh tokens stored in SQLite `user_sessions` (enabling immediate `/logout` and `/logout-all` revocation).
  - Roles: `researcher`, `analyst`, and `admin` enforced via `get_current_active_user` and `require_role(...)`.
- **Services (`backend/services/`)**:
  - `float_service.py`: CRUD, normalized `data_centers` lookup, geodesic distance & ETA calculations (`backend/utils/geo.py`), trajectory tracking.
  - `profile_service.py`: Parameterized filtering, summary stats, Pearson correlation matrix (`temperature`, `salinity`, `pressure`, `doxy`, `chla`, `bbp700`, `nitrate`, `ph_in_situ_total`), CSV formula-injection neutralization (`_csv_safe`).
  - `ingestion_service.py` & `api/v1/ingestion.py`: Enforces `MAX_UPLOAD_SIZE_BYTES` (`25 MB`), sanitizes filenames, verifies NetCDF-3/HDF5 magic bytes, parses `PLATFORM_NUMBER`, `LATITUDE`, `LONGITUDE`, `JULD`, `CYCLE_NUMBER`, `PRES`, `TEMP`, `PSAL`, and persists atomic `IngestionJob` logs.
  - `query_service.py`: Deterministic NL filter extraction (`ocean`, `platform_number`, `min_pressure`, `max_pressure`, requested BGC/CTD parameters) executed via SQLAlchemy ORM, with optional server-side OpenAI summary synthesis and `query_logs` auditing.

### 3. Database Layer (`backend/models/`, `alembic/`)
- **Engine (`backend/db/session.py`)**: SQLite (`sqlite:///./data/argo_system.db`) configured with `PRAGMA foreign_keys=ON`, `PRAGMA journal_mode=WAL`, and `PRAGMA busy_timeout=5000`.
- **Normalized Schema (`alembic/versions/`)**:
  - `users` (`id`, `email`, `username`, `hashed_password`, `role`, `is_active`, timestamps)
  - `user_sessions` (`id`, `user_id`, `jti`, `refresh_token_hash`, `ip_address`, `user_agent`, `expires_at`, `revoked_at`, `last_seen_at`)
  - `data_centers` (`id`, `code`, `name`, `country`, `repository_url`)
  - `argo_floats` (`id`, `platform_number`, `data_center_id`, `ocean`, `latitude`, `longitude`, `status`, ...)
  - `ingestion_jobs` (`id`, `user_id`, `file_name`, `file_sha256`, `platform_number`, `cycles_processed`, `profiles_inserted`, `trajectories_inserted`, `status`)
  - `argo_cycles` (`id`, `float_id`, `ingestion_job_id`, `cycle_number`, `direction`, `measured_at`, `data_mode`)
  - `argo_profiles` (`id`, `cycle_id`, `level`, `pressure`, `temperature`, `salinity`, `doxy`, `chla`, `bbp700`, `nitrate`, `ph_in_situ_total`)
  - `argo_trajectories` (`id`, `float_id`, `cycle_number`, `latitude`, `longitude`, `juld`)
  - `query_logs` (`id`, `user_id`, `user_query`, `generated_sql`, `row_count`, `execution_time_ms`, `success`)

### 4. AI / ML Layer (`ml/`)
- **Pipeline**: `data_fetcher.py` (IFREMER ARGO ERDDAP) -> `preprocessing.py` (QC `1/2` clean vs. QC `3/4` evaluation + cyclical day-of-year & `log1p(pressure)` features) -> `training.py` (`GroupShuffleSplit` by `platform_number` + 5-fold out-of-fold residuals) -> `evaluation.py` -> `prediction.py` (`ARGOModelPredictor`) -> `inference.py` (`MLInferenceService`).
- **Artifacts (`ml/artifacts/`)**: `ctd_regressor.joblib` (`Temp R² = 0.9870`, `Salinity R² = 0.9139` on 87,449 unseen float test observations) and `anomaly_detector.joblib` (`ROC-AUC = 0.7488` vs. real QC `3/4` flags).

---

## 3. Data & Security Flow

1. **Authentication**: `/register` -> `/login` issues HS256 JWT + httpOnly/JSON refresh token stored hashed in `user_sessions`; `httpClient` transparently rotates tokens on `401`.
2. **Ingestion & Storage**: Uploaded `.nc` files pass extension, 25 MB size, and magic-byte validation, then write normalized floats, cycles, profiles, and trajectories atomically inside SQLite transactions.
3. **Live ML Scoring**: `GET /api/v1/ml/dashboard-analysis` loads persisted SQLite `argo_profiles`, runs deterministic CTD regression + IsolationForest scoring, and returns Recharts-ready series without ever synthesizing placeholder values.
