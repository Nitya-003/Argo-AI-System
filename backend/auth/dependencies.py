"""FastAPI authentication, persistent session verification, and RBAC dependencies."""

from datetime import datetime, timezone
from typing import Callable, Tuple

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.auth.security import decode_access_token
from backend.core.config import Settings, get_settings
from backend.core.exceptions import AuthenticationError, AuthorizationError
from backend.db.session import get_db
from backend.models.user import User, UserSession

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def get_current_session(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Tuple[User, UserSession]:
    """Validate JWT and verify an active, non-revoked PostgreSQL session."""
    payload = decode_access_token(token, settings=settings)
    username = payload["sub"]
    jti = payload["jti"]

    user = db.scalar(select(User).where(User.username == username))
    if not user:
        raise AuthenticationError("User associated with token no longer exists")

    session_obj = db.scalar(
        select(UserSession).where(
            UserSession.jti == jti,
            UserSession.user_id == user.id,
        )
    )
    if not session_obj or session_obj.revoked_at is not None:
        raise AuthenticationError("Session has been revoked or logged out")

    now = datetime.now(timezone.utc)
    if _as_utc(session_obj.expires_at) <= now:
        raise AuthenticationError("Session has expired; please sign in again")

    session_obj.last_seen_at = now
    db.commit()
    return user, session_obj


def get_current_user(
    auth_ctx: Tuple[User, UserSession] = Depends(get_current_session),
) -> User:
    """Return the authenticated User from the verified session."""
    return auth_ctx[0]


def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """Ensure the authenticated user account is active."""
    if not current_user.is_active:
        raise AuthorizationError("User account is disabled")
    return current_user


def require_role(*allowed_roles: str) -> Callable[[User], User]:
    """Dependency factory enforcing one of the allowed user roles."""

    def _role_guard(current_user: User = Depends(get_current_active_user)) -> User:
        if current_user.role not in allowed_roles:
            raise AuthorizationError(
                f"Role '{current_user.role}' is not permitted; required: {', '.join(allowed_roles)}"
            )
        return current_user

    return _role_guard
