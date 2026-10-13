import hashlib
import hmac
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.auth.security import random_token, token_digest
from app.core.config import settings
from app.core.database import get_db
from app.models.identity import AuthSession, User

SESSION_COOKIE = "printeze_session"
SESSION_LIFETIME = timedelta(days=30)


def session_csrf(token: str) -> str:
    return hmac.new(settings.secret_key.encode(), f"csrf:{token}".encode(), hashlib.sha256).hexdigest()


@dataclass(frozen=True)
class SessionGrant:
    session: AuthSession
    token: str
    csrf_token: str


def issue_session(db: Session, user: User, request: Request) -> SessionGrant:
    token = random_token()
    csrf_token = session_csrf(token)
    session = AuthSession(
        user_id=user.id,
        token_digest=token_digest(token),
        csrf_digest=token_digest(csrf_token),
        session_version=user.session_version,
        ip_address=request.client.host if request.client else "",
        user_agent=request.headers.get("user-agent", "")[:500],
        expires_at=datetime.now(UTC) + SESSION_LIFETIME,
    )
    db.add(session)
    db.flush()
    return SessionGrant(session=session, token=token, csrf_token=csrf_token)


def get_current_session(
    request: Request, db: Session = Depends(get_db)
) -> AuthSession:
    raw_token = request.cookies.get(SESSION_COOKIE, "")
    if not raw_token:
        raise HTTPException(401, {"code": "AUTHENTICATION_REQUIRED", "message": "Sign in required."})
    auth_session = db.scalar(
        select(AuthSession).where(AuthSession.token_digest == token_digest(raw_token))
    )
    now = datetime.now(UTC)
    if auth_session is None or auth_session.revoked_at is not None:
        raise HTTPException(401, {"code": "INVALID_SESSION", "message": "Session is invalid."})
    expires_at = auth_session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= now or auth_session.session_version != auth_session.user.session_version or auth_session.user.status != "ACTIVE":
        raise HTTPException(401, {"code": "SESSION_EXPIRED", "message": "Session has expired."})
    return auth_session


def get_current_user(auth_session: AuthSession = Depends(get_current_session)) -> User:
    return auth_session.user


def require_customer(user: User = Depends(get_current_user)) -> User:
    if user.role != "CUSTOMER":
        raise HTTPException(403, {"code": "CUSTOMER_REQUIRED", "message": "Customer access required."})
    return user


def require_verified_customer(user: User = Depends(require_customer)) -> User:
    if not user.email_verified:
        raise HTTPException(403, {"code": "EMAIL_NOT_VERIFIED", "message": "Verify your email before checkout."})
    return user


def optional_current_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    if not request.cookies.get(SESSION_COOKIE):
        return None
    return get_current_session(request, db).user


def require_seller(user: User = Depends(get_current_user)) -> User:
    if user.role != "SELLER":
        raise HTTPException(403, {"code": "SELLER_REQUIRED", "message": "Seller access required."})
    return user


def require_active_seller(user: User = Depends(require_seller)) -> User:
    if user.seller_profile is None or user.seller_profile.status != "ACTIVE":
        raise HTTPException(403, {"code": "SELLER_NOT_ACTIVE", "message": "An approved active seller account is required."})
    return user


def require_csrf(
    auth_session: AuthSession = Depends(get_current_session),
    x_csrf_token: str = Header(default=""),
) -> AuthSession:
    supplied = token_digest(x_csrf_token) if x_csrf_token else ""
    if not supplied or not hmac.compare_digest(supplied, auth_session.csrf_digest):
        raise HTTPException(403, {"code": "CSRF_FAILED", "message": "Request verification failed."})
    return auth_session


def revoke_user_sessions(db: Session, user: User) -> None:
    db.execute(
        update(AuthSession)
        .where(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
