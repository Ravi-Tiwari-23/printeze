from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.dependencies import (
    SESSION_COOKIE,
    issue_session,
    require_csrf,
    require_customer,
    revoke_user_sessions,
)
from app.auth.rate_limit import login_limiter
from app.auth.schemas import AuthResponse, CustomerLogin, CustomerRegister, PasswordChange, UserRead
from app.auth.security import hash_password, verify_password
from app.auth.tokens import queue_verification
from app.core.config import settings
from app.core.database import get_db
from app.models.identity import AuthSession, CustomerProfile, User

router = APIRouter(prefix="/auth/customer", tags=["customer-auth"])


def user_read(user: User) -> UserRead:
    profile = user.customer_profile
    return UserRead(
        id=user.id,
        email=user.email,
        role=user.role,
        email_verified=user.email_verified,
        full_name=profile.full_name if profile else "",
        mobile=profile.mobile if profile else None,
    )


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=30 * 24 * 60 * 60,
        httponly=True,
        secure=settings.app_env == "production",
        samesite="lax",
        path="/",
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_customer(
    payload: CustomerRegister,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    email = str(payload.email).strip().lower()
    existing = db.scalar(select(User.id).where(func.lower(User.email) == email))
    if existing:
        raise HTTPException(409, {"code": "EMAIL_IN_USE", "message": "Email is already registered."})
    user = User(email=email, password_digest=hash_password(payload.password), role="CUSTOMER")
    user.customer_profile = CustomerProfile(full_name=payload.full_name, mobile=payload.mobile)
    db.add(user)
    db.flush()
    queue_verification(db, user)
    grant = issue_session(db, user, request)
    db.commit()
    set_session_cookie(response, grant.token)
    return AuthResponse(user=user_read(user), csrf_token=grant.csrf_token)


@router.post("/login", response_model=AuthResponse)
def login_customer(
    payload: CustomerLogin,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    email = str(payload.email).strip().lower()
    key = f"{request.client.host if request.client else 'unknown'}:{email}"
    if login_limiter.blocked(key):
        raise HTTPException(429, {"code": "RATE_LIMITED", "message": "Try again later."})
    user = db.scalar(select(User).where(func.lower(User.email) == email, User.role == "CUSTOMER"))
    if user is None or not verify_password(payload.password, user.password_digest):
        login_limiter.record_failure(key)
        raise HTTPException(401, {"code": "INVALID_CREDENTIALS", "message": "Email or password is incorrect."})
    login_limiter.clear_key(key)
    grant = issue_session(db, user, request)
    db.commit()
    set_session_cookie(response, grant.token)
    return AuthResponse(user=user_read(user), csrf_token=grant.csrf_token)


@router.get("/me", response_model=UserRead)
def current_customer(user: User = Depends(require_customer)) -> UserRead:
    return user_read(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout_customer(
    response: Response,
    auth_session: AuthSession = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> None:
    auth_session.revoked_at = func.now()
    db.commit()
    response.delete_cookie(SESSION_COOKIE, path="/")


@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
def change_customer_password(
    payload: PasswordChange,
    auth_session: AuthSession = Depends(require_csrf),
    user: User = Depends(require_customer),
    db: Session = Depends(get_db),
) -> None:
    if not verify_password(payload.current_password, user.password_digest):
        raise HTTPException(400, {"code": "PASSWORD_INCORRECT", "message": "Current password is incorrect."})
    user.password_digest = hash_password(payload.new_password)
    user.session_version += 1
    revoke_user_sessions(db, user)
    db.commit()
