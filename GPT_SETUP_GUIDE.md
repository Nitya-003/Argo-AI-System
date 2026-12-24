# Optional OpenAI (GPT) Integration Setup Guide

Natural-language queries in **ARGO AI SYSTEM** work **out of the box without an API key**: [`QueryService`](backend/services/query_service.py) extracts filters deterministically, executes parameterized SQLAlchemy 2.0 queries against SQLite, and returns exact descriptive statistics (`llm_provider: "sql-analytics-engine"`).

Configuring an OpenAI API key adds optional GPT-powered natural-language summaries on top of those verified database query metrics (`llm_provider: "openai:<OPENAI_MODEL>"`).

---

## 1. Obtain an OpenAI API Key

1. Sign in at [platform.openai.com](https://platform.openai.com).
2. Ensure API billing/credits are configured under **Account -> Billing**.
3. Create a secret key under **API Keys** (starts with `sk-`).

---

## 2. Configure Environment Variables

Add your key and preferred model to `.env` or `config.env` (both are gitignored by `.gitignore` and loaded by Pydantic [`Settings`](backend/core/config.py)):

```ini
OPENAI_API_KEY=sk-your-key-here
OPENAI_MODEL=gpt-4o-mini
```

Default settings if omitted:
- `OPENAI_API_KEY=` (disabled; uses built-in `sql-analytics-engine`)
- `OPENAI_MODEL=gpt-4o-mini`

> **Never commit `.env` or `config.env`**, and never put `OPENAI_API_KEY` into `frontend/` environment variables (`VITE_*`)—all OpenAI calls execute strictly server-side inside FastAPI.

Restart the backend (or rebuild/restart Docker Compose with `docker compose up -d`) so `Settings` picks up the updated key.

---

## 3. How `POST /api/v1/queries/analyze` Uses OpenAI

Inside [`QueryService._synthesize_insights`](backend/services/query_service.py):

1. Your question (e.g., `"Show shallow temperature and salinity profiles in the Indian Ocean"`) is parsed into structured allowlisted filters (`ocean`, `platform_number`, `min_pressure`, `max_pressure`, `parameters`).
2. SQLAlchemy 2.0 runs the parameterized query against SQLite (`argo_profiles` JOIN `argo_cycles` JOIN `argo_floats`).
3. Verified numerical summary statistics (`count`, `min`, `max`, `mean` temperature/salinity/pressure) are computed from the returned rows.
4. Only when `records` is non-empty **and** `OPENAI_API_KEY` is configured (and doesn't start with `"your_"`):
   - FastAPI calls `openai.OpenAI(api_key=...).chat.completions.create(...)` using `OPENAI_MODEL` (`max_tokens=220`, `temperature=0.2`), passing your question plus the verified database metrics.
   - If the OpenAI call fails or times out, `QueryService` logs a warning and gracefully falls back to returning the exact `sql-analytics-engine` factual summary without breaking the endpoint.
5. Every run is audited in SQLite's `query_logs` table and viewable via `GET /api/v1/queries/history`.

---

## 4. Testing in the UI (`/ai-lab`)

1. Start the backend (`port 8000`) and React frontend (`port 5173` dev or `port 3000` Docker).
2. Sign in and open **NL Query & ML** (`/ai-lab`).
3. Submit a query:
   - `"Show shallow temperature and salinity profiles in the Indian Ocean"`
   - `"Find salinity between 100 dbar and 500 dbar"`
   - `"Show oxygen and chlorophyll profiles for 2902999"`
4. Check the insights alert badge:
   - Shows `Insights (openai:gpt-4o-mini)` when OpenAI synthesis succeeded.
   - Shows `Insights (sql-analytics-engine)` when running in deterministic offline/keyless mode or fallback.

---

## Troubleshooting

| Symptom | Cause & Fix |
|---|---|
| Badge still shows `sql-analytics-engine` | Ensure `.env` / `config.env` is in the project root, `OPENAI_API_KEY` has no placeholder `"your_..."` prefix, and you restarted `uvicorn` / `docker compose`. Also note empty DB results return `sql-analytics-engine` immediately without spending tokens. |
| Key works locally but not in Docker | Verify `.env` is read by `docker-compose.yml` (`OPENAI_API_KEY: ${OPENAI_API_KEY:-}`) and run `docker compose up -d`. |
| OpenAI rate limit / quota error | `QueryService` logs a warning and automatically returns verified SQL statistics so the frontend remains responsive. |
