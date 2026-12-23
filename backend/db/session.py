"""SQLAlchemy 2.0 engine, pooling, and transaction management for SQLite."""

from collections.abc import Generator
from contextlib import contextmanager
import logging
from pathlib import Path
from typing import Any, Dict

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from backend.core.config import Settings, get_settings
from backend.models.base import Base

logger = logging.getLogger(__name__)


def _ensure_sqlite_parent_dir(db_url: str) -> None:
    if db_url.startswith("sqlite:///") and not db_url.endswith(":memory:"):
        raw_path = db_url.replace("sqlite:///", "", 1)
        if raw_path:
            Path(raw_path).parent.mkdir(parents=True, exist_ok=True)


def build_engine(settings: Settings | None = None) -> Engine:
    """Build a configured SQLAlchemy 2.0 Engine for SQLite."""
    cfg = settings or get_settings()
    db_url = cfg.effective_database_url
    _ensure_sqlite_parent_dir(db_url)

    engine_kwargs: Dict[str, Any] = {
        "pool_pre_ping": True,
        "echo": cfg.DB_ECHO,
    }
    if db_url.startswith("sqlite"):
        engine_kwargs["connect_args"] = {"check_same_thread": False, "timeout": 15}

    db_engine = create_engine(db_url, **engine_kwargs)

    if db_url.startswith("sqlite"):
        @event.listens_for(db_engine, "connect")
        def _enable_sqlite_pragmas(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA busy_timeout=5000")
            cursor.close()

    return db_engine


engine = build_engine()
SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def init_db() -> None:
    """Ensure ORM metadata is registered (creates tables only when AUTO_CREATE_TABLES=true)."""
    import backend.models  # noqa: F401 - register all ORM models on Base.metadata

    settings = get_settings()
    if settings.AUTO_CREATE_TABLES:
        Base.metadata.create_all(bind=engine)
        logger.info("Auto-created database tables via SQLAlchemy metadata")


def check_db_connection(db: Session) -> bool:
    """Execute a lightweight query to verify live database connectivity."""
    db.execute(text("SELECT 1"))
    return True


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Provide a transactional scope around a series of database operations."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_db() -> Generator[Session, None, None]:
    """Yield a transactional SQLAlchemy 2.0 Session per HTTP request."""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
