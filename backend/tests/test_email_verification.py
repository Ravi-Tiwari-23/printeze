from collections.abc import Generator
from datetime import timedelta

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.rate_limit import login_limiter
from app.auth.tokens import consume_one_time_token, issue_one_time_token
from app.core.database import Base, get_db
from app.main import app
from app.models import EmailDelivery, OneTimeToken, SellerProfile, User


@pytest.fixture
def email_client() -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        with sessions() as session:
            yield session

    login_limiter.clear()
    app.dependency_overrides[get_db] = override_db
    with TestClient(app, base_url="https://testserver") as client:
        yield client, sessions
    app.dependency_overrides.clear()
    login_limiter.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def customer_payload(email: str = "verify@example.com") -> dict[str, object]:
    return {
        "full_name": "Verified Customer",
        "email": email,
        "password": "Verification-password-2026!",
        "confirm_password": "Verification-password-2026!",
        "accept_terms": True,
    }


def test_one_time_token_is_digest_only_single_use_and_expiring(email_client) -> None:
    _client, sessions = email_client
    with sessions.begin() as db:
        user = User(email="token@example.com", password_digest="unused", role="CUSTOMER")
        db.add(user)
        db.flush()
        raw = issue_one_time_token(db, user, "EMAIL_VERIFICATION", timedelta(minutes=30))
        token_id = db.scalar(select(OneTimeToken.id))
    with sessions() as db:
        token = db.get(OneTimeToken, token_id)
        assert token is not None
        assert raw not in token.token_digest
        assert len(token.token_digest) == 64
        consumed = consume_one_time_token(db, raw, "EMAIL_VERIFICATION")
        assert consumed.email == "token@example.com"
        db.commit()
        with pytest.raises(HTTPException) as used:
            consume_one_time_token(db, raw, "EMAIL_VERIFICATION")
        assert used.value.status_code == 400
    with sessions.begin() as db:
        user = db.scalar(select(User).where(User.email == "token@example.com"))
        expired = issue_one_time_token(db, user, "PASSWORD_RESET", timedelta(seconds=-1))
    with sessions() as db, pytest.raises(HTTPException) as expiry:
        consume_one_time_token(db, expired, "PASSWORD_RESET")
    assert expiry.value.status_code == 400


def test_customer_verification_dispatches_welcome_and_resend_is_throttled(email_client) -> None:
    client, sessions = email_client
    registered = client.post("/api/v1/auth/customer/register", json=customer_payload())
    assert registered.status_code == 201
    csrf = registered.json()["csrf_token"]
    with sessions() as db:
        verification = db.scalar(select(EmailDelivery).where(EmailDelivery.template == "customer_verify"))
        token = db.scalar(select(OneTimeToken).where(OneTimeToken.purpose == "EMAIL_VERIFICATION"))
        assert verification is not None
        assert token is not None
        raw = verification.decrypted_payload()["token"]
        assert raw not in token.token_digest

    throttled = client.post(
        "/api/v1/auth/verification/resend", headers={"X-CSRF-Token": csrf}
    )
    assert throttled.status_code == 429

    verified = client.post("/api/v1/auth/verify", json={"token": raw})
    assert verified.status_code == 200
    assert verified.json()["email_verified"] is True
    with sessions() as db:
        templates = list(db.scalars(select(EmailDelivery.template)))
        assert templates.count("customer_welcome") == 1


def test_seller_verification_advances_to_pending_approval(email_client) -> None:
    client, sessions = email_client
    payload = {
        "owner_name": "Asha Verma", "email": "seller-verify@example.com",
        "mobile": "+91 98765 43210", "password": "Seller-password-2026!",
        "confirm_password": "Seller-password-2026!", "shop_name": "Verify Prints",
        "shop_description": "Custom print manufacturing services.",
        "shop_address": "14 College Road", "city": "Jaipur", "state": "Rajasthan",
        "pin_code": "302001", "years_experience": "YEARS_3_5",
        "business_type": "Proprietorship", "category_slugs": ["t-shirts"],
        "accept_seller_agreement": True,
    }
    assert client.post("/api/v1/auth/seller/register", json=payload).status_code == 201
    with sessions() as db:
        delivery = db.scalar(select(EmailDelivery).where(EmailDelivery.template == "seller_verify"))
        assert delivery is not None
        raw = delivery.decrypted_payload()["token"]
    assert client.post("/api/v1/auth/verify", json={"token": raw}).status_code == 200
    with sessions() as db:
        profile = db.scalar(select(SellerProfile))
        assert profile is not None and profile.status == "PENDING_APPROVAL"
        templates = list(db.scalars(select(EmailDelivery.template)))
        assert "seller_acknowledgement" in templates


def test_password_reset_expires_sessions_and_changes_password(email_client) -> None:
    client, sessions = email_client
    assert client.post(
        "/api/v1/auth/customer/register", json=customer_payload("reset@example.com")
    ).status_code == 201
    assert client.post(
        "/api/v1/auth/password/forgot", json={"email": "reset@example.com"}
    ).status_code == 202
    with sessions() as db:
        delivery = db.scalar(
            select(EmailDelivery)
            .where(EmailDelivery.template == "password_reset")
            .order_by(EmailDelivery.created_at.desc())
        )
        assert delivery is not None
        raw = delivery.decrypted_payload()["token"]
    reset = client.post(
        "/api/v1/auth/password/reset",
        json={
            "token": raw,
            "new_password": "Reset-password-2026!",
            "confirm_password": "Reset-password-2026!",
        },
    )
    assert reset.status_code == 204
    assert client.get("/api/v1/auth/customer/me").status_code == 401
    assert client.post(
        "/api/v1/auth/customer/login",
        json={"email": "reset@example.com", "password": "Reset-password-2026!"},
    ).status_code == 200
