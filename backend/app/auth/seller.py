import re
from enum import StrEnum
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.customer import set_session_cookie
from app.auth.dependencies import issue_session, require_seller
from app.auth.rate_limit import login_limiter
from app.auth.schemas import CustomerLogin
from app.auth.security import hash_password, verify_password
from app.auth.tokens import queue_verification
from app.core.database import get_db
from app.marketplace.categories import create_memberships
from app.models.identity import SellerProfile, User

router = APIRouter(prefix="/auth/seller", tags=["seller-auth"])
GSTIN_PATTERN = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")


class SellerStatus(StrEnum):
    PENDING_EMAIL_VERIFICATION = "PENDING_EMAIL_VERIFICATION"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    REJECTED = "REJECTED"


class ExperienceRange(StrEnum):
    LESS_THAN_1 = "LESS_THAN_1"
    YEARS_1_2 = "YEARS_1_2"
    YEARS_3_5 = "YEARS_3_5"
    YEARS_6_10 = "YEARS_6_10"
    MORE_THAN_10 = "MORE_THAN_10"


def validate_gstin(value: str | None) -> str | None:
    if value is None or not value.strip():
        return None
    normalized = value.strip().upper()
    if not GSTIN_PATTERN.fullmatch(normalized):
        raise ValueError("GSTIN format is invalid")
    return normalized


class SellerRegister(BaseModel):
    owner_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    mobile: str = Field(min_length=7, max_length=30)
    password: str = Field(min_length=12, max_length=128)
    confirm_password: str = Field(min_length=12, max_length=128)
    shop_name: str = Field(min_length=2, max_length=180)
    shop_description: str = Field(min_length=10, max_length=5000)
    shop_address: str = Field(min_length=5, max_length=1000)
    city: str = Field(min_length=2, max_length=100)
    state: str = Field(min_length=2, max_length=100)
    pin_code: str = Field(pattern=r"^[0-9]{6}$")
    shop_logo_url: str | None = Field(default=None, max_length=1000)
    years_experience: ExperienceRange
    business_type: str = Field(min_length=2, max_length=100)
    gstin: str | None = None
    gst_registered: bool | None = None
    category_slugs: list[str] = Field(min_length=1)
    accept_seller_agreement: Literal[True]

    @field_validator("gstin")
    @classmethod
    def valid_gstin(cls, value: str | None) -> str | None:
        return validate_gstin(value)

    @field_validator("category_slugs")
    @classmethod
    def normalized_categories(cls, value: list[str]) -> list[str]:
        normalized = list(dict.fromkeys(item.strip().lower() for item in value if item.strip()))
        if not normalized:
            raise ValueError("Select at least one product category")
        return normalized

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        self.email = self.email.lower()
        return self


class SellerRead(BaseModel):
    id: str
    email: str
    email_verified: bool
    owner_name: str
    mobile: str
    shop_name: str
    shop_description: str
    city: str
    state: str
    years_experience: str
    business_type: str
    gstin: str | None
    gst_registered: bool | None
    category_slugs: list[str]
    status: str


class SellerAuthResponse(BaseModel):
    seller: SellerRead
    csrf_token: str


def seller_read(user: User) -> SellerRead:
    profile = user.seller_profile
    if profile is None:
        raise HTTPException(409, {"code": "SELLER_PROFILE_MISSING", "message": "Seller profile is missing."})
    return SellerRead(
        id=user.id,
        email=user.email,
        email_verified=user.email_verified,
        owner_name=profile.owner_name,
        mobile=profile.mobile,
        shop_name=profile.shop_name,
        shop_description=profile.shop_description,
        city=profile.city,
        state=profile.state,
        years_experience=profile.years_experience,
        business_type=profile.business_type,
        gstin=profile.gstin,
        gst_registered=profile.gst_registered,
        category_slugs=profile.requested_category_slugs,
        status=profile.status,
    )


@router.post("/register", response_model=SellerAuthResponse, status_code=status.HTTP_201_CREATED)
def register_seller(
    payload: SellerRegister,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> SellerAuthResponse:
    email = str(payload.email).strip().lower()
    if db.scalar(select(User.id).where(func.lower(User.email) == email)):
        raise HTTPException(409, {"code": "EMAIL_IN_USE", "message": "Email is already registered."})
    if db.scalar(select(SellerProfile.user_id).where(func.lower(SellerProfile.shop_name) == payload.shop_name.strip().lower())):
        raise HTTPException(409, {"code": "SHOP_NAME_IN_USE", "message": "Shop name is already registered."})
    user = User(email=email, password_digest=hash_password(payload.password), role="SELLER")
    user.seller_profile = SellerProfile(
        owner_name=payload.owner_name.strip(),
        mobile=payload.mobile.strip(),
        shop_name=payload.shop_name.strip(),
        shop_description=payload.shop_description.strip(),
        shop_address=payload.shop_address.strip(),
        city=payload.city.strip(),
        state=payload.state.strip(),
        pin_code=payload.pin_code,
        shop_logo_url=payload.shop_logo_url,
        years_experience=payload.years_experience.value,
        business_type=payload.business_type.strip(),
        gstin=payload.gstin,
        gst_registered=payload.gst_registered,
        requested_category_slugs=payload.category_slugs,
        status=SellerStatus.PENDING_EMAIL_VERIFICATION.value,
    )
    db.add(user)
    db.flush()
    create_memberships(db, user.id, payload.category_slugs)
    queue_verification(db, user)
    grant = issue_session(db, user, request)
    db.commit()
    set_session_cookie(response, grant.token)
    return SellerAuthResponse(seller=seller_read(user), csrf_token=grant.csrf_token)


@router.post("/login", response_model=SellerAuthResponse)
def login_seller(
    payload: CustomerLogin,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> SellerAuthResponse:
    email = str(payload.email).strip().lower()
    key = f"seller:{request.client.host if request.client else 'unknown'}:{email}"
    if login_limiter.blocked(key):
        raise HTTPException(429, {"code": "RATE_LIMITED", "message": "Try again later."})
    user = db.scalar(select(User).where(func.lower(User.email) == email, User.role == "SELLER"))
    if user is None or not verify_password(payload.password, user.password_digest):
        login_limiter.record_failure(key)
        raise HTTPException(401, {"code": "INVALID_CREDENTIALS", "message": "Email or password is incorrect."})
    login_limiter.clear_key(key)
    grant = issue_session(db, user, request)
    db.commit()
    set_session_cookie(response, grant.token)
    return SellerAuthResponse(seller=seller_read(user), csrf_token=grant.csrf_token)


@router.get("/me", response_model=SellerRead)
def current_seller(user: User = Depends(require_seller)) -> SellerRead:
    return seller_read(user)
