"""Tests for the ARGO ML pipeline, saved artifacts, and FastAPI inference endpoints."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Generator

from fastapi.testclient import TestClient
import pandas as pd
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from backend.core.config import Settings
from backend.db.session import Base, get_db
from backend.main import create_app
from ml.prediction import ARGOModelPredictor
from ml.preprocessing import build_ctd_feature_frame, prepare_training_datasets


@pytest.fixture()
def api_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    monkeypatch.setattr("backend.auth.security.PBKDF2_ITERATIONS", 10_000)
    db_file = tmp_path / "test_ml_api.db"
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

    app = create_app(
        settings=Settings(
            DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
            JWT_SECRET_KEY="test-secret-key-for-ml-inference-suite-32bytes",
        )
    )
    app.dependency_overrides[get_db] = _override_get_db

    with TestClient(app) as client:
        yield client


def test_preprocessing_filters_qc_and_bounds() -> None:
    raw = pd.DataFrame([
        {
            "platform_number": "2902119",
            "time": "2024-01-15T00:00:00Z",
            "latitude": 15.0,
            "longitude": 72.0,
            "pres": 10.0,
            "temp": 28.5,
            "psal": 35.2,
            "pres_qc": 1,
            "temp_qc": 1,
            "psal_qc": 1,
        },
        {
            "platform_number": "2902119",
            "time": "2024-01-15T00:00:00Z",
            "latitude": 15.0,
            "longitude": 72.0,
            "pres": 50.0,
            "temp": 26.0,
            "psal": 35.4,
            "pres_qc": 1,
            "temp_qc": 4,
            "psal_qc": 1,
        },
        {
            "platform_number": "2902119",
            "time": "2024-01-15T00:00:00Z",
            "latitude": 15.0,
            "longitude": 72.0,
            "pres": 9999.0,  # out of bounds
            "temp": 99.0,
            "psal": 35.0,
            "pres_qc": 1,
            "temp_qc": 1,
            "psal_qc": 1,
        },
    ])
    clean_df, flagged_df = prepare_training_datasets(raw)
    assert len(clean_df) == 1
    assert len(flagged_df) == 1

    feats = build_ctd_feature_frame(15.0, 72.0, [10.0, 500.0], datetime(2024, 1, 15, tzinfo=timezone.utc))
    assert list(feats.columns) == [
        "latitude",
        "longitude",
        "pressure",
        "log1p_pressure",
        "day_of_year_sin",
        "day_of_year_cos",
    ]
    assert len(feats) == 2


def test_saved_artifacts_deterministic_and_physically_consistent() -> None:
    predictor = ARGOModelPredictor()
    dt = datetime(2024, 4, 15, tzinfo=timezone.utc)

    run1 = predictor.predict_ctd_profile(15.0, 72.0, [10.0, 200.0, 1500.0], dt)
    run2 = predictor.predict_ctd_profile(15.0, 72.0, [10.0, 200.0, 1500.0], dt)
    assert run1 == run2  # strictly deterministic, no random predictions

    # Physical consistency: surface warmer than 200 dbar, which is warmer than 1500 dbar
    assert run1[0]["predicted_temperature"] > run1[1]["predicted_temperature"] > run1[2]["predicted_temperature"]
    assert 20.0 <= run1[0]["predicted_temperature"] <= 33.0
    assert 1.0 <= run1[2]["predicted_temperature"] <= 8.0

    # Normal surface Arabian Sea profile should not trigger anomaly
    normal = predictor.score_anomaly(
        latitude=15.0,
        longitude=72.0,
        pressure=10.0,
        temperature=run1[0]["predicted_temperature"],
        salinity=run1[0]["predicted_salinity"],
        observed_at=dt,
    )
    assert normal["is_anomaly"] is False

    # Physically impossible deep-water spike (29°C at 1800 dbar) should flag anomaly
    extreme = predictor.score_anomaly(
        latitude=15.0,
        longitude=72.0,
        pressure=1800.0,
        temperature=29.0,
        salinity=28.0,
        observed_at=dt,
    )
    assert extreme["is_anomaly"] is True
    assert extreme["delta_temperature"] > 20.0


def test_ml_fastapi_endpoints(api_client: TestClient) -> None:
    # Public model-info returns real metrics and limitations
    info = api_client.get("/api/v1/ml/model-info")
    assert info.status_code == 200
    info_body = info.json()
    assert info_body["metrics"]["ctd_regression"]["overall"]["temperature"]["r2"] > 0.9
    assert len(info_body["metadata"]["limitations"]) >= 3

    # Unauthenticated predict/detect blocked
    assert (
        api_client.post(
            "/api/v1/ml/predict",
            json={"latitude": 15.0, "longitude": 72.0, "pressures": [10.0]},
        ).status_code
        == 401
    )

    # Register & login
    api_client.post(
        "/api/v1/auth/register",
        json={"email": "mluser@example.org", "username": "mluser", "password": "StrongPassword123!"},
    )
    login = api_client.post(
        "/api/v1/auth/login",
        json={"username_or_email": "mluser", "password": "StrongPassword123!"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Valid prediction
    pred = api_client.post(
        "/api/v1/ml/predict",
        headers=headers,
        json={
            "latitude": 14.5,
            "longitude": 73.0,
            "pressures": [5.0, 100.0, 1000.0],
            "observed_at": "2024-07-15T00:00:00Z",
        },
    )
    assert pred.status_code == 200, pred.text
    points = pred.json()["predictions"]
    assert len(points) == 3
    assert points[0]["predicted_temperature"] > points[2]["predicted_temperature"]

    # Valid anomaly check
    anom = api_client.post(
        "/api/v1/ml/detect-anomaly",
        headers=headers,
        json={
            "latitude": 14.5,
            "longitude": 73.0,
            "pressure": 1500.0,
            "temperature": 30.0,
            "salinity": 29.0,
            "observed_at": "2024-07-15T00:00:00Z",
        },
    )
    assert anom.status_code == 200, anom.text
    assert anom.json()["is_anomaly"] is True

    # Invalid coordinates rejected cleanly (422)
    bad = api_client.post(
        "/api/v1/ml/predict",
        headers=headers,
        json={"latitude": 200.0, "longitude": 73.0, "pressures": [10.0]},
    )
    assert bad.status_code == 422


def test_dashboard_analysis_endpoint_uses_real_db_rows_only(api_client: TestClient) -> None:
    # Unauthenticated request rejected
    assert api_client.get("/api/v1/ml/dashboard-analysis").status_code == 401

    api_client.post(
        "/api/v1/auth/register",
        json={"email": "dash@example.org", "username": "dashuser", "password": "StrongPassword123!"},
    )
    login = api_client.post(
        "/api/v1/auth/login",
        json={"username_or_email": "dashuser", "password": "StrongPassword123!"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Empty DB returns 0 evaluated points and null errors (never fabricated numbers)
    empty_res = api_client.get("/api/v1/ml/dashboard-analysis", headers=headers)
    assert empty_res.status_code == 200, empty_res.text
    empty_body = empty_res.json()
    assert empty_body["summary"]["total_evaluated"] == 0
    assert empty_body["summary"]["temperature_rmse"] is None
    assert empty_body["observations"] == []

    # Persist real float and two profile levels:
    # 1) expected surface values returned by /ml/predict (should be scored Normal)
    # 2) extreme deep spike (should be scored Anomaly)
    pred_surface = api_client.post(
        "/api/v1/ml/predict",
        headers=headers,
        json={
            "latitude": 15.0,
            "longitude": 72.0,
            "pressures": [10.0],
            "observed_at": "2024-04-15T00:00:00Z",
        },
    ).json()["predictions"][0]

    flt = api_client.post(
        "/api/v1/floats",
        headers=headers,
        json={
            "platform_number": "2902888",
            "ocean": "Indian Ocean",
            "latitude": 15.0,
            "longitude": 72.0,
        },
    )
    assert flt.status_code == 201, flt.text

    p_normal = api_client.post(
        "/api/v1/profiles",
        headers=headers,
        json={
            "platform_number": "2902888",
            "cycle_number": 1,
            "level": 0,
            "pressure": 10.0,
            "temperature": pred_surface["predicted_temperature"],
            "salinity": pred_surface["predicted_salinity"],
            "measured_at": "2024-04-15T00:00:00Z",
        },
    )
    assert p_normal.status_code == 201, p_normal.text

    p_anomaly = api_client.post(
        "/api/v1/profiles",
        headers=headers,
        json={
            "platform_number": "2902888",
            "cycle_number": 1,
            "level": 1,
            "pressure": 1800.0,
            "temperature": 29.0,
            "salinity": 28.0,
            "measured_at": "2024-04-15T00:00:00Z",
        },
    )
    assert p_anomaly.status_code == 201, p_anomaly.text

    live_res = api_client.get(
        "/api/v1/ml/dashboard-analysis?platform_number=2902888",
        headers=headers,
    )
    assert live_res.status_code == 200, live_res.text
    live_body = live_res.json()
    assert "2902888" in live_body["available_platforms"]
    assert live_body["summary"]["total_evaluated"] == 2
    assert live_body["summary"]["anomaly_count"] == 1
    assert live_body["summary"]["anomaly_rate"] == 0.5
    assert live_body["summary"]["temperature_rmse"] > 0
    assert len(live_body["observations"]) == 2
    assert live_body["observations"][0]["is_anomaly"] is False
    assert live_body["observations"][1]["is_anomaly"] is True
