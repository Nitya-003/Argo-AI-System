#!/usr/bin/env sh
set -eu

mkdir -p /app/data

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
  echo "[entrypoint] Running Alembic SQLite migrations (upgrade head)..."
  alembic upgrade head
fi

echo "[entrypoint] Starting Uvicorn FastAPI server..."
exec uvicorn backend.main:app --host 0.0.0.0 --port "${PORT:-8000}" --workers "${WEB_WORKERS:-1}"
