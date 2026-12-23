"""Comprehensive security test suite for ARGO AI SYSTEM."""

from pathlib import Path
from typing import Generator

from fastapi.testclient import TestClient
from pydantic import ValidationError as PydanticValidationError
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from backend.core.config import DEFAULT_DEV_JWT_SECRET, Settings
from backend.db.session import Base, get_db
from backend.main import create_app


def _build_test_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **setting_overrides) -> TestClient:
    monkeypatch.setattr("backend.auth.security.PBKDF2_ITERATIONS", 10_000)
    db_file = tmp_path / "test_security.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def _override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    cfg = Settings(
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        JWT_SECRET_KEY="unit-test-secret-key-at-least-thirty-two-bytes-long",
        **setting_overrides,
    )
    app = create_app(settings=cfg)
    app.dependency_overrides[get_db] = _override_get_db
    return TestClient(app)


def test_settings_enforce_production_secrets_and_strict_cors() -> None:
    with pytest.raises(PydanticValidationError):
        Settings(ENVIRONMENT="production", JWT_SECRET_KEY=DEFAULT_DEV_JWT_SECRET)

    with pytest.raises(PydanticValidationError):
        Settings(CORS_ORIGINS=["*"])

    with pytest.raises(PydanticValidationError):
        Settings(ENVIRONMENT="production", JWT_SECRET_KEY="a" * 40, DEBUG=True)


def test_sensitive_endpoints_require_authentication_and_set_security_headers(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with _build_test_client(tmp_path, monkeypatch) as client:
        protected_gets = [
            "/api/v1/auth/me",
            "/api/v1/auth/sessions",
            "/api/v1/auth/users",
            "/api/v1/floats",
            "/api/v1/floats/nearby?latitude=15&longitude=72",
            "/api/v1/floats/2902119",
            "/api/v1/floats/2902119/trajectories",
            "/api/v1/profiles",
            "/api/v1/profiles/stats",
            "/api/v1/profiles/bgc-comparison",
            "/api/v1/profiles/export",
            "/api/v1/queries/history",
            "/api/v1/ingestion/jobs",
            "/api/v1/ml/dashboard-analysis",
        ]
        for path in protected_gets:
            res = client.get(path)
            assert res.status_code == 401, f"Expected 401 on {path}, got {res.status_code}"
            assert res.headers.get("X-Content-Type-Options") == "nosniff"
            assert res.headers.get("X-Frame-Options") == "DENY"
            assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"


def test_password_strength_and_sanitized_validation_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with _build_test_client(tmp_path, monkeypatch) as client:
        weak_secret = "weakpass"
        res = client.post(
            "/api/v1/auth/register",
            json={
                "email": "weak@example.org",
                "username": "weakuser",
                "password": weak_secret,
            },
        )
        assert res.status_code == 422
        assert res.json()["error"]["code"] == "validation_error"
        assert weak_secret not in res.text
        assert res.headers.get("Cache-Control") == "no-store, no-cache, must-revalidate"


def test_rate_limiting_and_upload_and_csv_protection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with _build_test_client(
        tmp_path,
        monkeypatch,
        RATE_LIMIT_AUTH_PER_MINUTE=3,
        MAX_UPLOAD_SIZE_BYTES=2048,
    ) as client:
        # Register (count 1)
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": "sec@example.org",
                "username": "secuser",
                "password": "StrongPassword123!",
            },
        )
        assert reg.status_code == 201

        # Login (count 2)
        login = client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "secuser", "password": "StrongPassword123!"},
        )
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        # Bad login (count 3)
        bad = client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "secuser", "password": "WrongPassword123!"},
        )
        assert bad.status_code == 401

        # 4th auth attempt within 1 minute hits 429 rate limit
        throttled = client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "secuser", "password": "WrongPassword123!"},
        )
        assert throttled.status_code == 429
        assert throttled.json()["error"]["code"] == "rate_limit_exceeded"
        assert int(throttled.headers["Retry-After"]) >= 1

        # Spoofed .nc signature rejected cleanly
        spoofed = client.post(
            "/api/v1/ingestion/netcdf",
            headers=headers,
            files={"file": ("../../evil.nc", b"NOT_A_REAL_NETCDF_HEADER", "application/octet-stream")},
        )
        assert spoofed.status_code == 422

        # Oversized upload rejected cleanly
        oversized = client.post(
            "/api/v1/ingestion/netcdf",
            headers=headers,
            files={"file": ("big.nc", b"CDF\x01" + b"0" * 4096, "application/octet-stream")},
        )
        assert oversized.status_code == 422

        # CSV formula injection neutralization when exporting string values
        assert (
            client.post(
                "/api/v1/floats",
                headers=headers,
                json={"platform_number": "-EVIL_FLOAT", "ocean": "Indian Ocean"},
            ).status_code
            == 201
        )
        assert (
            client.post(
                "/api/v1/profiles",
                headers=headers,
                json={
                    "platform_number": "-EVIL_FLOAT",
                    "cycle_number": 1,
                    "level": 0,
                    "pressure": 10.0,
                    "temperature": 25.0,
                    "salinity": 35.0,
                },
            ).status_code
            == 201
        )
        csv_export = client.get("/api/v1/profiles/export?platform_number=-EVIL_FLOAT", headers=headers)
        assert csv_export.status_code == 200
        assert "'-EVIL_FLOAT" in csv_export.text
