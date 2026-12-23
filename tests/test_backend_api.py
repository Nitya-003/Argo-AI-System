"""End-to-end integration tests for the ARGO AI System FastAPI backend."""

from pathlib import Path
from typing import Generator

from fastapi.testclient import TestClient
import netCDF4 as nc
import numpy as np
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from backend.core.config import Settings
from backend.db.session import Base, get_db
from backend.main import create_app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    """Create a FastAPI TestClient backed by an isolated SQLite database."""
    monkeypatch.setattr("backend.auth.security.PBKDF2_ITERATIONS", 10_000)
    db_file = tmp_path / "test_argo.db"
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

    test_settings = Settings(
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        JWT_SECRET_KEY="test-secret-key-for-argo-backend-suite-32bytes",
        OPENAI_API_KEY=None,
    )
    app = create_app(settings=test_settings)
    app.dependency_overrides[get_db] = _override_get_db

    with TestClient(app) as test_client:
        test_client._testing_session_maker = TestingSessionLocal  # type: ignore[attr-defined]
        yield test_client


def _register_and_login(client: TestClient, username: str = "oceanographer") -> dict[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"{username}@example.org",
            "username": username,
            "password": "StrongPassword123!",
            "full_name": "Dr. Ocean Researcher",
        },
    )
    assert reg.status_code == 201, reg.text

    login = client.post(
        "/api/v1/auth/login",
        json={"username_or_email": username, "password": "StrongPassword123!"},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_root(client: TestClient) -> None:
    root = client.get("/")
    assert root.status_code == 200
    assert root.json()["service"] == "ARGO AI System API"

    live = client.get("/api/v1/health")
    assert live.status_code == 200
    assert live.json()["status"] == "ok"

    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 200
    assert ready.json()["database"] == "connected"


def test_authentication_and_rbac_flow(client: TestClient) -> None:
    headers = _register_and_login(client, "alice")

    # Duplicate registration fails with 409
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@example.org",
            "username": "alice2",
            "password": "StrongPassword123!",
        },
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "conflict"

    # Bad password fails with 401
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"username_or_email": "alice", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # OAuth2 form endpoint creates a persisted session
    oauth_res = client.post(
        "/api/v1/auth/token",
        data={"username": "alice", "password": "StrongPassword123!"},
    )
    assert oauth_res.status_code == 200
    token_data = oauth_res.json()
    assert token_data["token_type"] == "bearer"
    assert token_data["session_id"] >= 1
    oauth_headers = {"Authorization": f"Bearer {token_data['access_token']}"}

    # Authenticated /me & /sessions succeed; unauthenticated fails
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["username"] == "alice"
    alice_id = me.json()["id"]

    sessions = client.get("/api/v1/auth/sessions", headers=oauth_headers)
    assert sessions.status_code == 200
    assert len(sessions.json()) >= 2
    assert any(s["is_current"] for s in sessions.json())

    # Refresh rotates JTI and invalidates the previous access token
    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": token_data["refresh_token"]},
    )
    assert refreshed.status_code == 200
    new_access = refreshed.json()["access_token"]
    assert client.get("/api/v1/auth/me", headers=oauth_headers).status_code == 401
    new_headers = {"Authorization": f"Bearer {new_access}"}
    assert client.get("/api/v1/auth/me", headers=new_headers).status_code == 200

    # Logout revokes current session immediately
    logged_out = client.post("/api/v1/auth/logout", headers=new_headers)
    assert logged_out.status_code == 200
    assert client.get("/api/v1/auth/me", headers=new_headers).status_code == 401

    # RBAC: researcher cannot access admin endpoints (403)
    assert client.get("/api/v1/auth/users", headers=headers).status_code == 403

    # Promote alice to admin in DB and verify admin RBAC access
    from backend.models.user import User
    from sqlalchemy import select

    with client._testing_session_maker() as db:  # type: ignore[attr-defined]
        alice_row = db.scalar(select(User).where(User.id == alice_id))
        alice_row.role = "admin"
        db.commit()

    users_list = client.get("/api/v1/auth/users", headers=headers)
    assert users_list.status_code == 200
    assert len(users_list.json()) >= 1

    # Logout-all revokes alice's remaining session
    assert client.post("/api/v1/auth/logout-all", headers=headers).status_code == 200
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401

    no_auth = client.get("/api/v1/auth/me")
    assert no_auth.status_code == 401


def test_float_crud_proximity_and_trajectories(client: TestClient) -> None:
    headers = _register_and_login(client, "float_ops")

    # Unauthenticated creation blocked
    unauth = client.post(
        "/api/v1/floats",
        json={"platform_number": "2902119", "ocean": "Indian Ocean"},
    )
    assert unauth.status_code == 401

    # Validation error on out-of-range latitude
    invalid = client.post(
        "/api/v1/floats",
        headers=headers,
        json={"platform_number": "2902119", "latitude": 120.0, "longitude": 72.0},
    )
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "validation_error"

    # Create two floats
    f1 = client.post(
        "/api/v1/floats",
        headers=headers,
        json={
            "platform_number": "2902119",
            "ocean": "Indian Ocean",
            "institution": "INCOIS",
            "latitude": 15.5,
            "longitude": 72.3,
        },
    )
    assert f1.status_code == 201
    f2 = client.post(
        "/api/v1/floats",
        headers=headers,
        json={
            "platform_number": "2902120",
            "ocean": "Indian Ocean",
            "institution": "INCOIS",
            "latitude": 10.0,
            "longitude": 76.0,
        },
    )
    assert f2.status_code == 201

    # Unauthenticated read/write blocked
    assert client.get("/api/v1/floats").status_code == 401

    # List & Get
    listed = client.get("/api/v1/floats?ocean=Indian", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 2

    fetched = client.get("/api/v1/floats/2902119", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["institution"] == "INCOIS"

    # Update
    updated = client.patch(
        "/api/v1/floats/2902119",
        headers=headers,
        json={"status": "Maintenance"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "Maintenance"

    # Proximity search near Kochi (9.93N, 76.26E) -> 2902120 should be closest
    nearby = client.get("/api/v1/floats/nearby?latitude=9.93&longitude=76.26&radius_km=1000", headers=headers)
    assert nearby.status_code == 200
    body = nearby.json()
    assert body["count"] == 2
    assert body["floats"][0]["platform_number"] == "2902120"
    assert body["floats"][0]["distance_km"] < body["floats"][1]["distance_km"]

    # Trajectories
    traj_add = client.post(
        "/api/v1/floats/2902119/trajectories",
        headers=headers,
        json={
            "platform_number": "2902119",
            "cycle_number": 1,
            "latitude": 15.6,
            "longitude": 72.4,
            "juld": "2026-01-15T12:00:00Z",
        },
    )
    assert traj_add.status_code == 201
    traj_list = client.get("/api/v1/floats/2902119/trajectories", headers=headers)
    assert traj_list.status_code == 200
    assert len(traj_list.json()) == 1

    # Researcher cannot delete float (403); analyst/admin can delete (204)
    forbidden_del = client.delete("/api/v1/floats/2902120", headers=headers)
    assert forbidden_del.status_code == 403

    from backend.models.user import User
    from sqlalchemy import select

    with client._testing_session_maker() as db:  # type: ignore[attr-defined]
        ops_user = db.scalar(select(User).where(User.username == "float_ops"))
        ops_user.role = "analyst"
        db.commit()

    deleted = client.delete("/api/v1/floats/2902120", headers=headers)
    assert deleted.status_code == 204
    missing = client.get("/api/v1/floats/2902120", headers=headers)
    assert missing.status_code == 404


def test_profiles_analytics_queries_and_export(client: TestClient) -> None:
    headers = _register_and_login(client, "analyst")

    # Register float
    assert (
        client.post(
            "/api/v1/floats",
            headers=headers,
            json={
                "platform_number": "2902201",
                "ocean": "Indian Ocean",
                "latitude": 14.2,
                "longitude": 73.1,
            },
        ).status_code
        == 201
    )

    # Missing parent float -> 404
    orphan = client.post(
        "/api/v1/profiles",
        headers=headers,
        json={"platform_number": "9999999", "cycle_number": 1, "pressure": 10.0},
    )
    assert orphan.status_code == 404

    # Insert three profile depth levels
    samples = [
        {"platform_number": "2902201", "cycle_number": 1, "level": 0, "pressure": 5.0, "temperature": 29.0, "salinity": 35.1, "doxy": 210.0, "chla": 0.4},
        {"platform_number": "2902201", "cycle_number": 1, "level": 1, "pressure": 50.0, "temperature": 27.0, "salinity": 35.3, "doxy": 185.0, "chla": 0.8},
        {"platform_number": "2902201", "cycle_number": 1, "level": 2, "pressure": 200.0, "temperature": 18.0, "salinity": 35.6, "doxy": 90.0, "chla": 0.1},
    ]
    for sample in samples:
        res = client.post("/api/v1/profiles", headers=headers, json=sample)
        assert res.status_code == 201

    # Unauthenticated profile/export blocked
    assert client.get("/api/v1/profiles").status_code == 401
    assert client.get("/api/v1/profiles/export").status_code == 401

    # Depth filter
    shallow = client.get("/api/v1/profiles?platform_number=2902201&max_pressure=60", headers=headers)
    assert shallow.status_code == 200
    assert shallow.json()["total"] == 2

    # Statistics
    stats = client.get("/api/v1/profiles/stats?platform_number=2902201", headers=headers)
    assert stats.status_code == 200
    assert stats.json()["total_profiles"] == 3
    assert stats.json()["temperature"]["min"] == 18.0
    assert stats.json()["temperature"]["max"] == 29.0

    # BGC Comparison
    bgc = client.get("/api/v1/profiles/bgc-comparison?platforms=2902201&parameters=temperature&parameters=doxy", headers=headers)
    assert bgc.status_code == 200
    assert bgc.json()["total_samples"] == 3
    assert "temperature" in bgc.json()["correlations"]

    # CSV Export
    csv_res = client.get("/api/v1/profiles/export?platform_number=2902201", headers=headers)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "2902201" in csv_res.text

    # Natural-language query against persisted DB rows
    nl_res = client.post(
        "/api/v1/queries/analyze",
        headers=headers,
        json={"query": "Show shallow temperature and salinity profiles in the Indian Ocean", "limit": 20},
    )
    assert nl_res.status_code == 200
    nl_body = nl_res.json()
    assert nl_body["row_count"] == 2
    assert "p.pressure <= 100.0" in nl_body["generated_sql"]
    assert "29.0" in nl_body["insights"] or "28.00" in nl_body["insights"]

    history = client.get("/api/v1/queries/history", headers=headers)
    assert history.status_code == 200
    assert len(history.json()) == 1


def test_real_netcdf_ingestion(client: TestClient, tmp_path: Path) -> None:
    headers = _register_and_login(client, "ingestor")

    # Reject non-.nc file
    bad_upload = client.post(
        "/api/v1/ingestion/netcdf",
        headers=headers,
        files={"file": ("notes.txt", b"not netcdf", "text/plain")},
    )
    assert bad_upload.status_code == 422

    # Build a real valid NetCDF ARGO file via netCDF4
    nc_path = tmp_path / "argo_2902999.nc"
    with nc.Dataset(nc_path, "w") as ds:
        ds.createDimension("N_PROF", 1)
        ds.createDimension("N_LEVELS", 3)
        ds.createDimension("STRING8", 8)
        ds.ocean = "Indian Ocean"
        ds.institution = "INCOIS"

        plat = ds.createVariable("PLATFORM_NUMBER", "S1", ("N_PROF", "STRING8"))
        plat[0, :] = list("2902999 ")

        lat = ds.createVariable("LATITUDE", "f4", ("N_PROF",))
        lat[:] = [12.5]
        lon = ds.createVariable("LONGITUDE", "f4", ("N_PROF",))
        lon[:] = [74.8]
        juld = ds.createVariable("JULD", "f8", ("N_PROF",))
        juld[:] = [27000.0]
        cyc = ds.createVariable("CYCLE_NUMBER", "i4", ("N_PROF",))
        cyc[:] = [14]

        pres = ds.createVariable("PRES", "f4", ("N_PROF", "N_LEVELS"))
        pres[0, :] = np.array([5.0, 25.0, 100.0], dtype=np.float32)
        temp = ds.createVariable("TEMP", "f4", ("N_PROF", "N_LEVELS"))
        temp[0, :] = np.array([28.9, 27.6, 22.1], dtype=np.float32)
        psal = ds.createVariable("PSAL", "f4", ("N_PROF", "N_LEVELS"))
        psal[0, :] = np.array([35.0, 35.2, 35.5], dtype=np.float32)

    raw_nc = nc_path.read_bytes()
    res = client.post(
        "/api/v1/ingestion/netcdf",
        headers=headers,
        files={"file": ("argo_2902999.nc", raw_nc, "application/x-netcdf")},
    )
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["platform_number"] == "2902999"
    assert body["profiles_inserted"] == 3
    assert body["trajectories_inserted"] == 1

    # Confirm persisted in DB via GET endpoints
    flt = client.get("/api/v1/floats/2902999", headers=headers)
    assert flt.status_code == 200
    profs = client.get("/api/v1/profiles?platform_number=2902999", headers=headers)
    assert profs.status_code == 200
    assert profs.json()["total"] == 3
    assert body["ingestion_job_id"] is not None

    jobs_res = client.get("/api/v1/ingestion/jobs", headers=headers)
    assert jobs_res.status_code == 200
    jobs = jobs_res.json()
    assert len(jobs) == 1
    assert jobs[0]["id"] == body["ingestion_job_id"]
    assert jobs[0]["platform_number"] == "2902999"
    assert jobs[0]["status"] == "completed"


def test_alembic_upgrade_downgrade_sqlite(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify Alembic migrations run cleanly end-to-end against SQLite."""
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import inspect

    db_file = tmp_path / "alembic_verify.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")

    from backend.core.config import get_settings

    get_settings.cache_clear()
    try:
        alembic_cfg = Config("alembic.ini")
        command.upgrade(alembic_cfg, "head")

        engine = create_engine(f"sqlite:///{db_file.as_posix()}")
        tables = set(inspect(engine).get_table_names())
        expected = {
            "alembic_version",
            "users",
            "user_sessions",
            "data_centers",
            "argo_floats",
            "ingestion_jobs",
            "argo_cycles",
            "argo_profiles",
            "argo_trajectories",
            "query_logs",
        }
        assert expected.issubset(tables)

        command.downgrade(alembic_cfg, "base")
        tables_after = set(inspect(engine).get_table_names())
        assert "argo_profiles" not in tables_after
    finally:
        get_settings.cache_clear()
