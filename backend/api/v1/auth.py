"""Authentication, session management, logout, and RBAC endpoints."""

from typing import List, Optional, Tuple

from fastapi import APIRouter, Cookie, Depends, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm

from backend.api.deps import get_auth_service
from backend.auth.dependencies import (
    get_current_active_user,
    get_current_session,
    require_role,
)
from backend.core.config import Settings, get_settings
from backend.models.user import User, UserSession
from backend.schemas.auth import (
    RefreshTokenRequest,
    TokenResponse,
    UserLogin,
    UserRead,
    UserRoleUpdate,
    UserRegister,
    UserSessionRead,
)
from backend.schemas.common import MessageResponse
from backend.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication & Sessions"])


def _set_refresh_cookie(response: Response, refresh_token: str, settings: Settings) -> None:
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        samesite="lax",
        secure=(settings.ENVIRONMENT == "production"),
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path="/",
    )


def _clear_refresh_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(key=settings.REFRESH_COOKIE_NAME, path="/")


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
def register(
    payload: UserRegister,
    auth_service: AuthService = Depends(get_auth_service),
) -> UserRead:
    """Create a new researcher account."""
    return auth_service.register_user(payload)


@router.post("/login", response_model=TokenResponse, summary="JSON login creating a DB session")
def login(
    payload: UserLogin,
    request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    """Authenticate with username or email and password, persisting a UserSession."""
    token_resp = auth_service.issue_token_for_credentials(
        username_or_email=payload.username_or_email,
        password=payload.password,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("User-Agent"),
    )
    _set_refresh_cookie(response, token_resp.refresh_token, settings)
    return token_resp


@router.post("/token", response_model=TokenResponse, summary="OAuth2 password flow token endpoint")
def oauth2_token(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    """Standard OAuth2 form-encoded login endpoint for Swagger UI and HTTP clients."""
    token_resp = auth_service.issue_token_for_credentials(
        username_or_email=form_data.username,
        password=form_data.password,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("User-Agent"),
    )
    _set_refresh_cookie(response, token_resp.refresh_token, settings)
    return token_resp


@router.post("/refresh", response_model=TokenResponse, summary="Rotate refresh token and issue new JWT")
def refresh_token(
    request: Request,
    response: Response,
    payload: Optional[RefreshTokenRequest] = None,
    argo_refresh_token: Optional[str] = Cookie(default=None, alias="argo_refresh_token"),
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    """Rotate refresh token from JSON body or httpOnly cookie and return a fresh JWT."""
    raw_token = (payload.refresh_token if payload and payload.refresh_token else None) or argo_refresh_token
    token_resp = auth_service.refresh_session(
        raw_refresh_token=raw_token,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("User-Agent"),
    )
    _set_refresh_cookie(response, token_resp.refresh_token, settings)
    return token_resp


@router.post("/logout", response_model=MessageResponse, summary="Logout and revoke current session")
def logout(
    response: Response,
    auth_ctx: Tuple[User, UserSession] = Depends(get_current_session),
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> MessageResponse:
    """Revoke the active PostgreSQL session so the current JWT can no longer be used."""
    user, session_obj = auth_ctx
    auth_service.logout_session(session_obj)
    _clear_refresh_cookie(response, settings)
    return MessageResponse(message="Logged out successfully", detail=f"Session revoked for {user.username}")


@router.post("/logout-all", response_model=MessageResponse, summary="Revoke all sessions for current user")
def logout_all(
    response: Response,
    current_user: User = Depends(get_current_active_user),
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> MessageResponse:
    """Revoke every active session owned by the authenticated user."""
    count = auth_service.logout_all_sessions(current_user.id)
    _clear_refresh_cookie(response, settings)
    return MessageResponse(message="All sessions revoked", detail=f"Revoked {count} active session(s)")


@router.get("/sessions", response_model=List[UserSessionRead], summary="List active user sessions")
def list_sessions(
    auth_ctx: Tuple[User, UserSession] = Depends(get_current_session),
    auth_service: AuthService = Depends(get_auth_service),
) -> List[UserSessionRead]:
    """Return active non-revoked sessions for the current user."""
    user, current_session = auth_ctx
    return auth_service.list_active_sessions(user.id, current_session.jti)


@router.get("/me", response_model=UserRead, summary="Get authenticated user profile")
def read_current_user(current_user: User = Depends(get_current_active_user)) -> UserRead:
    """Return the currently authenticated user's profile."""
    return UserRead.model_validate(current_user)


@router.get("/users", response_model=List[UserRead], summary="List all users (admin only)")
def list_users(
    _admin: User = Depends(require_role("admin")),
    auth_service: AuthService = Depends(get_auth_service),
) -> List[UserRead]:
    """Admin-only RBAC endpoint listing all registered users."""
    return auth_service.list_users()


@router.patch("/users/{user_id}/role", response_model=UserRead, summary="Update user role (admin only)")
def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    _admin: User = Depends(require_role("admin")),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserRead:
    """Admin-only RBAC endpoint assigning a role to a user."""
    return auth_service.update_user_role(user_id=user_id, role=payload.role)
