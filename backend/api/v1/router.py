"""API v1 router aggregation."""

from fastapi import APIRouter

from backend.api.v1 import auth, floats, health, ingestion, ml, profiles, queries

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(floats.router)
api_router.include_router(profiles.router)
api_router.include_router(queries.router)
api_router.include_router(ingestion.router)
api_router.include_router(ml.router)
