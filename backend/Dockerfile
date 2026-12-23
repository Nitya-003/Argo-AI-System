FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000

WORKDIR /app

# Runtime system library for scikit-learn (OpenMP)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --upgrade pip && pip install -r ./backend/requirements.txt

COPY alembic.ini ./alembic.ini
COPY alembic ./alembic
COPY backend ./backend
COPY ml ./ml

RUN sed -i 's/\r$//' ./backend/entrypoint.sh \
    && chmod +x ./backend/entrypoint.sh \
    && addgroup --system argo \
    && adduser --system --ingroup argo --home /home/argo argo \
    && mkdir -p /app/data \
    && chown -R argo:argo /app

USER argo

EXPOSE 8000

HEALTHCHECK --interval=20s --timeout=5s --start-period=25s --retries=3 \
  CMD python -c "import urllib.request; r = urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health/ready', timeout=3); assert r.status == 200"

ENTRYPOINT ["./backend/entrypoint.sh"]
