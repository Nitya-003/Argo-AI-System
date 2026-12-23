"""FastAPI application factory and ASGI entrypoint for ARGO AI System."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.v1.router import api_router
from backend.core.config import Settings, get_settings
from backend.core.exceptions import register_exception_handlers
from backend.core.logging import RequestLoggingMiddleware, configure_logging
from backend.core.security_middleware import RateLimitMiddleware, SecurityHeadersMiddleware
from backend.db.session import build_engine, check_db_connection, init_db

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app_instance: FastAPI):
    """Initialize database schema (if enabled) and verify SQLite connectivity on startup."""
    init_db()
    settings: Settings = getattr(app_instance.state, "settings", None) or get_settings()
    try:
        startup_engine = build_engine(settings)
        from sqlalchemy.orm import Session

        with Session(startup_engine) as db:
            check_db_connection(db)
        startup_engine.dispose()
        logger.info("ARGO AI System backend started (SQLite connection verified)")
    except Exception as exc:
        logger.warning("ARGO AI System backend started; database check deferred (%s)", type(exc).__name__)
    yield
    logger.info("ARGO AI System backend shutting down")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the standalone FastAPI backend application."""
    cfg = settings or get_settings()
    configure_logging(cfg.LOG_LEVEL)

    app = FastAPI(
        title=cfg.APP_NAME,
        version=cfg.APP_VERSION,
        description=(
            "Modular REST API backend for ARGO oceanographic float telemetry, "
            "NetCDF ingestion, biogeochemical analytics, and natural-language SQL queries."
        ),
        docs_url=None if cfg.is_production else "/docs",
        redoc_url=None if cfg.is_production else "/redoc",
        openapi_url=None if cfg.is_production else "/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = cfg
    if settings is not None:
        app.dependency_overrides[get_settings] = lambda: cfg

    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(RateLimitMiddleware, settings=cfg)
    app.add_middleware(SecurityHeadersMiddleware, settings=cfg)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID", "X-RateLimit-Limit", "X-RateLimit-Remaining", "Retry-After"],
    )

    register_exception_handlers(app)
    app.include_router(api_router, prefix=cfg.API_V1_PREFIX)

    @app.get("/", tags=["Root"], summary="API service metadata")
    def root() -> dict[str, str]:
        return {
            "service": cfg.APP_NAME,
            "version": cfg.APP_VERSION,
            "health": f"{cfg.API_V1_PREFIX}/health",
        }

    return app


app = create_app()
