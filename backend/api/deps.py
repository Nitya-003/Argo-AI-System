"""FastAPI dependency injection providers for services and settings."""

from fastapi import Depends
from sqlalchemy.orm import Session

from backend.core.config import Settings, get_settings
from backend.db.session import get_db
from backend.services.auth_service import AuthService
from backend.services.float_service import FloatService
from backend.services.ingestion_service import IngestionService
from backend.services.profile_service import ProfileService
from backend.services.query_service import QueryService
from ml.inference import MLInferenceService, get_ml_inference_service


def get_auth_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthService:
    """Provide an AuthService bound to the current request DB session."""
    return AuthService(db=db, settings=settings)


def get_float_service(db: Session = Depends(get_db)) -> FloatService:
    """Provide a FloatService bound to the current request DB session."""
    return FloatService(db=db)


def get_profile_service(db: Session = Depends(get_db)) -> ProfileService:
    """Provide a ProfileService bound to the current request DB session."""
    return ProfileService(db=db)


def get_query_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> QueryService:
    """Provide a QueryService bound to the current request DB session."""
    return QueryService(db=db, settings=settings)


def get_ingestion_service(db: Session = Depends(get_db)) -> IngestionService:
    """Provide an IngestionService bound to the current request DB session."""
    return IngestionService(db=db)


def get_inference_service() -> MLInferenceService:
    """Provide the cached ARGO ML inference service."""
    return get_ml_inference_service()
