"""Authentication, persistent session lifecycle, and RBAC user service."""

from datetime import datetime, timedelta, timezone
import logging
from typing import List, Optional

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from backend.auth.security import (
    create_access_token,
    generate_jti,
    generate_refresh_token,
    hash_password,
    hash_token,
    verify_password,
)
from backend.core.config import Settings
from backend.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
)
from backend.models.user import User, UserSession
from backend.schemas.auth import TokenResponse, UserRead, UserRegister, UserSessionRead

logger = logging.getLogger(__name__)


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


class AuthService:
    """Handles user registration, credential auth, PostgreSQL sessions, logout, and RBAC."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings

    def register_user(self, payload: UserRegister) -> UserRead:
        """Create a new user account after verifying email and username uniqueness."""
        existing = self.db.scalar(
            select(User).where(or_(User.email == payload.email, User.username == payload.username))
        )
        if existing:
            if existing.email == payload.email:
                raise ConflictError("An account with this email already exists")
            raise ConflictError("Username is already taken")

        user = User(
            email=payload.email,
            username=payload.username,
            full_name=payload.full_name,
            hashed_password=hash_password(payload.password),
            role="researcher",
            is_active=True,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        logger.info("Registered new user username=%s", user.username)
        return UserRead.model_validate(user)

    def authenticate_user(self, username_or_email: str, password: str) -> User:
        """Verify user credentials and return the active User model."""
        identifier = username_or_email.strip()
        user: Optional[User] = self.db.scalar(
            select(User).where(
                or_(User.username == identifier, User.email == identifier.lower())
            )
        )
        if not user or not verify_password(password, user.hashed_password):
            raise AuthenticationError("Incorrect username/email or password")

        if not user.is_active:
            raise AuthorizationError("User account is disabled")

        return user

    def issue_token_for_credentials(
        self,
        username_or_email: str,
        password: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> TokenResponse:
        """Authenticate credentials, persist a UserSession row, and issue JWT + refresh token."""
        user = self.authenticate_user(username_or_email, password)
        now = datetime.now(timezone.utc)
        jti = generate_jti()
        raw_refresh = generate_refresh_token()

        session_obj = UserSession(
            user_id=user.id,
            jti=jti,
            refresh_token_hash=hash_token(raw_refresh),
            ip_address=ip_address[:64] if ip_address else None,
            user_agent=user_agent[:512] if user_agent else None,
            expires_at=now + timedelta(days=self.settings.REFRESH_TOKEN_EXPIRE_DAYS),
            last_seen_at=now,
        )
        self.db.add(session_obj)
        self.db.commit()
        self.db.refresh(session_obj)

        access_token = create_access_token(
            subject=user.username,
            jti=jti,
            extra_claims={"role": user.role, "uid": user.id},
            settings=self.settings,
        )
        logger.info("Created auth session id=%s user=%s", session_obj.id, user.username)
        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh,
            token_type="bearer",
            expires_in_minutes=self.settings.ACCESS_TOKEN_EXPIRE_MINUTES,
            session_id=session_obj.id,
            user=UserRead.model_validate(user),
        )

    def refresh_session(
        self,
        raw_refresh_token: Optional[str],
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> TokenResponse:
        """Validate a refresh token, rotate session secrets, and issue a new access token."""
        if not raw_refresh_token:
            raise AuthenticationError("Refresh token is missing")

        token_hash = hash_token(raw_refresh_token)
        session_obj = self.db.scalar(
            select(UserSession).where(UserSession.refresh_token_hash == token_hash)
        )
        if not session_obj or session_obj.revoked_at is not None:
            raise AuthenticationError("Refresh token is invalid or revoked")

        now = datetime.now(timezone.utc)
        if _as_utc(session_obj.expires_at) <= now:
            raise AuthenticationError("Refresh session has expired")

        user = self.db.scalar(select(User).where(User.id == session_obj.user_id))
        if not user or not user.is_active:
            raise AuthorizationError("User account is inactive or unavailable")

        new_jti = generate_jti()
        new_refresh = generate_refresh_token()
        session_obj.jti = new_jti
        session_obj.refresh_token_hash = hash_token(new_refresh)
        session_obj.last_seen_at = now
        session_obj.expires_at = now + timedelta(days=self.settings.REFRESH_TOKEN_EXPIRE_DAYS)
        if ip_address:
            session_obj.ip_address = ip_address[:64]
        if user_agent:
            session_obj.user_agent = user_agent[:512]
        self.db.commit()

        access_token = create_access_token(
            subject=user.username,
            jti=new_jti,
            extra_claims={"role": user.role, "uid": user.id},
            settings=self.settings,
        )
        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh,
            token_type="bearer",
            expires_in_minutes=self.settings.ACCESS_TOKEN_EXPIRE_MINUTES,
            session_id=session_obj.id,
            user=UserRead.model_validate(user),
        )

    def logout_session(self, session_obj: UserSession) -> None:
        """Revoke the current server-side session."""
        session_obj.revoked_at = datetime.now(timezone.utc)
        self.db.commit()
        logger.info("Revoked session id=%s user_id=%s", session_obj.id, session_obj.user_id)

    def logout_all_sessions(self, user_id: int) -> int:
        """Revoke all active sessions for a user and return count revoked."""
        now = datetime.now(timezone.utc)
        active = self.db.scalars(
            select(UserSession).where(
                UserSession.user_id == user_id,
                UserSession.revoked_at.is_(None),
            )
        ).all()
        for sess in active:
            sess.revoked_at = now
        self.db.commit()
        logger.info("Revoked %d sessions for user_id=%s", len(active), user_id)
        return len(active)

    def list_active_sessions(self, user_id: int, current_jti: str) -> List[UserSessionRead]:
        """List non-revoked, unexpired sessions for the authenticated user."""
        now = datetime.now(timezone.utc)
        rows = self.db.scalars(
            select(UserSession)
            .where(
                UserSession.user_id == user_id,
                UserSession.revoked_at.is_(None),
                UserSession.expires_at > now,
            )
            .order_by(UserSession.last_seen_at.desc())
        ).all()
        return [
            UserSessionRead(
                id=row.id,
                ip_address=row.ip_address,
                user_agent=row.user_agent,
                created_at=row.created_at,
                last_seen_at=row.last_seen_at,
                expires_at=row.expires_at,
                is_current=(row.jti == current_jti),
            )
            for row in rows
        ]

    def list_users(self) -> List[UserRead]:
        """List all registered user accounts (admin RBAC)."""
        rows = self.db.scalars(select(User).order_by(User.id.asc())).all()
        return [UserRead.model_validate(row) for row in rows]

    def update_user_role(self, user_id: int, role: str) -> UserRead:
        """Update a user's RBAC role (admin RBAC)."""
        user = self.db.scalar(select(User).where(User.id == user_id))
        if not user:
            raise NotFoundError(f"User id={user_id} not found")
        user.role = role
        self.db.commit()
        self.db.refresh(user)
        logger.info("Updated role user_id=%s role=%s", user_id, role)
        return UserRead.model_validate(user)
