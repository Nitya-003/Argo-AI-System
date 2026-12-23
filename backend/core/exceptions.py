"""Domain exceptions and centralized FastAPI error handlers."""

import logging
from typing import Any, Dict, Optional

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from backend.core.logging import request_id_ctx
from ml.prediction import ModelArtifactsMissingError

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Base application exception mapped to structured HTTP error responses."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        code: str = "bad_request",
        details: Optional[Any] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details


class NotFoundError(AppException):
    """Raised when a requested resource does not exist."""

    def __init__(self, message: str = "Resource not found", details: Optional[Any] = None) -> None:
        super().__init__(message, status.HTTP_404_NOT_FOUND, "not_found", details)


class ConflictError(AppException):
    """Raised when a uniqueness or state conflict occurs."""

    def __init__(self, message: str = "Resource already exists", details: Optional[Any] = None) -> None:
        super().__init__(message, status.HTTP_409_CONFLICT, "conflict", details)


class AuthenticationError(AppException):
    """Raised when credentials or tokens are invalid."""

    def __init__(self, message: str = "Invalid authentication credentials", details: Optional[Any] = None) -> None:
        super().__init__(message, status.HTTP_401_UNAUTHORIZED, "unauthorized", details)


class AuthorizationError(AppException):
    """Raised when an authenticated user lacks required permissions."""

    def __init__(self, message: str = "Insufficient permissions", details: Optional[Any] = None) -> None:
        super().__init__(message, status.HTTP_403_FORBIDDEN, "forbidden", details)


class DataProcessingError(AppException):
    """Raised when NetCDF or oceanographic payload processing fails."""

    def __init__(self, message: str = "Failed to process oceanographic data", details: Optional[Any] = None) -> None:
        super().__init__(message, status.HTTP_422_UNPROCESSABLE_CONTENT, "processing_error", details)


class ValidationError(AppException):
    """Raised when domain or file input validation fails."""

    def __init__(self, message: str = "Validation failed", details: Optional[Any] = None) -> None:
        super().__init__(message, status.HTTP_422_UNPROCESSABLE_CONTENT, "validation_error", details)


def _error_payload(code: str, message: str, details: Optional[Any] = None) -> Dict[str, Any]:
    """Build a uniform JSON error envelope."""
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "request_id": request_id_ctx.get("-"),
        }
    }


def _sanitize_validation_errors(errors: Any) -> list[Dict[str, Any]]:
    """Return safe validation error metadata without echoing raw secrets or payloads."""
    sanitized: list[Dict[str, Any]] = []
    for err in errors:
        sanitized.append(
            {
                "loc": err.get("loc", ()),
                "msg": err.get("msg", "Invalid input"),
                "type": err.get("type", "value_error"),
            }
        )
    return sanitized


def register_exception_handlers(app: FastAPI) -> None:
    """Attach global exception handlers to the FastAPI application."""

    @app.exception_handler(AppException)
    async def handle_app_exception(_: Request, exc: AppException) -> JSONResponse:
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == status.HTTP_401_UNAUTHORIZED else None
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(exc.code, exc.message, exc.details),
            headers=headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=_error_payload(
                "validation_error",
                "Request validation failed",
                _sanitize_validation_errors(exc.errors()),
            ),
        )

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(_: Request, exc: IntegrityError) -> JSONResponse:
        logger.warning("Database integrity error: %s", type(exc.orig).__name__ if exc.orig else "IntegrityError")
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content=_error_payload("database_conflict", "Database constraint violation"),
        )

    @app.exception_handler(SQLAlchemyError)
    async def handle_sqlalchemy_error(_: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.error("Database operation failed (%s)", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_error_payload("database_error", "A database error occurred"),
        )

    @app.exception_handler(ModelArtifactsMissingError)
    async def handle_missing_model_artifacts(_: Request, _exc: ModelArtifactsMissingError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=_error_payload("model_unavailable", "ML inference service is temporarily unavailable"),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
        logger.error("Unhandled server error (%s)", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_error_payload("internal_server_error", "An unexpected error occurred"),
        )
