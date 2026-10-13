from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field, model_validator
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.auth.dependencies import (
    get_current_user,
    require_csrf,
    revoke_user_sessions,
)
from app.auth.rate_limit import FixedWindowLimiter
from app.auth.security import hash_password, random_token, token_digest
from app.core.config import settings
from app.core.database import get_db
from app.models.identity import User
from app.models.notifications import EmailDelivery, OneTimeToken
from app.notifications.outbox import enqueue_email

router = APIRouter(prefix="/auth", tags=["account-tokens"])
VERIFY_TTL = timedelta(hours=24)
RESET_TTL = timedelta(hours=1)
RESEND_WINDOW = timedelta(seconds=60)
reset_limiter = FixedWindowLimiter(5,300)


def issue_one_time_token(
    db: Session, user: User, purpose: str, ttl: timedelta
) -> str:
    raw = random_token()
    db.add(
        OneTimeToken(
            user_id=user.id,
            purpose=purpose,
            token_digest=token_digest(raw),
            expires_at=datetime.now(UTC) + ttl,
        )
    )
    db.flush()
    return raw


def consume_one_time_token(db: Session, raw: str, purpose: str) -> User:
    token = db.scalar(
        select(OneTimeToken).where(
            OneTimeToken.token_digest == token_digest(raw),
            OneTimeToken.purpose == purpose,
        )
    )
    if token is None or token.used_at is not None:
        raise HTTPException(400, {"code": "TOKEN_INVALID", "message": "Link is invalid or already used."})
    expires_at = token.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= datetime.now(UTC):
        raise HTTPException(400, {"code": "TOKEN_EXPIRED", "message": "Link has expired."})
    claimed=db.execute(update(OneTimeToken).where(OneTimeToken.id==token.id,OneTimeToken.used_at.is_(None),OneTimeToken.expires_at>datetime.now(UTC)).values(used_at=datetime.now(UTC)).execution_options(synchronize_session="fetch"))
    if claimed.rowcount!=1:
        raise HTTPException(400,"Link has already been used or expired.")
    db.flush()
    return token.user


def queue_verification(db: Session, user: User) -> EmailDelivery:
    raw = issue_one_time_token(db, user, "EMAIL_VERIFICATION", VERIFY_TTL)
    seller = user.role == "SELLER"
    name = (
        user.seller_profile.owner_name
        if seller and user.seller_profile
        else user.customer_profile.full_name
    )
    return enqueue_email(
        db,
        "seller_verify" if seller else "customer_verify",
        user.email,
        {
            "name": name,
            "token": raw,
            "verification_url": f"{settings.frontend_origin}/account/verify?token={raw}",
        },
        f"verify:{user.id}:{token_digest(raw)}",
    )


class TokenInput(BaseModel):
    token: str = Field(min_length=20, max_length=500)


class ForgotPasswordInput(BaseModel):
    email: EmailStr


class ResetPasswordInput(TokenInput):
    new_password: str = Field(min_length=12, max_length=128)
    confirm_password: str = Field(min_length=12, max_length=128)

    @model_validator(mode="after")
    def passwords_match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


@router.post("/verification/resend", status_code=status.HTTP_202_ACCEPTED)
def resend_verification(
    _csrf=Depends(require_csrf),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if user.email_verified:
        return {"status": "already_verified"}
    latest = db.scalar(
        select(OneTimeToken)
        .where(
            OneTimeToken.user_id == user.id,
            OneTimeToken.purpose == "EMAIL_VERIFICATION",
        )
        .order_by(OneTimeToken.created_at.desc())
    )
    if latest is not None:
        created_at = latest.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=UTC)
        if created_at > datetime.now(UTC) - RESEND_WINDOW:
            raise HTTPException(429, {"code": "RESEND_THROTTLED", "message": "Please wait before requesting another email."})
    queue_verification(db, user)
    db.commit()
    return {"status": "queued"}


@router.post("/verify")
def verify_email(payload: TokenInput, db: Session = Depends(get_db)) -> dict[str, object]:
    user = consume_one_time_token(db, payload.token, "EMAIL_VERIFICATION")
    user.email_verified = True
    if user.role == "SELLER" and user.seller_profile:
        user.seller_profile.status = "PENDING_APPROVAL"
        enqueue_email(
            db,
            "seller_acknowledgement",
            user.email,
            {"name": user.seller_profile.owner_name, "shop_name": user.seller_profile.shop_name},
            f"seller-ack:{user.id}",
        )
        enqueue_email(db,"admin_seller_application",settings.admin_notification_email,
                      {"name":"Marketplace team","action_url":f"{settings.frontend_origin}/admin/dashboard","reason":"A verified seller application is ready for review."},f"seller-application:{user.id}")
    elif user.customer_profile:
        enqueue_email(
            db,
            "customer_welcome",
            user.email,
            {"name": user.customer_profile.full_name},
            f"customer-welcome:{user.id}",
        )
    db.commit()
    return {"email_verified": True, "role": user.role}


@router.post("/password/forgot", status_code=status.HTTP_202_ACCEPTED)
def forgot_password(
    payload: ForgotPasswordInput, request: Request, db: Session = Depends(get_db)
) -> dict[str, str]:
    key=f"{request.client.host if request.client else 'unknown'}:{str(payload.email).lower()}"
    if reset_limiter.blocked(key):
        raise HTTPException(429,"Please wait before requesting another reset.")
    reset_limiter.record_failure(key)
    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    if user is not None:
        raw = issue_one_time_token(db, user, "PASSWORD_RESET", RESET_TTL)
        enqueue_email(
            db,
            "password_reset",
            user.email,
            {
                "name": (
                    user.customer_profile.full_name
                    if user.customer_profile
                    else user.seller_profile.owner_name if user.seller_profile else "Staff member"
                ),
                "token": raw,
                "reset_url": f"{settings.frontend_origin}/account/reset-password?token={raw}",
            },
            f"password-reset:{user.id}:{token_digest(raw)}",
        )
        db.commit()
    return {"status": "accepted"}


@router.post("/password/reset", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(payload: ResetPasswordInput, db: Session = Depends(get_db)) -> None:
    user = consume_one_time_token(db, payload.token, "PASSWORD_RESET")
    if user.role not in {"CUSTOMER","SELLER"} and len(payload.new_password)<12:
        raise HTTPException(422,"Staff passwords require at least 12 characters.")
    user.password_digest = hash_password(payload.new_password)
    user.session_version += 1
    revoke_user_sessions(db, user)
    db.commit()
