from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.rate_limit import login_limiter
from app.auth.seller import validate_gstin
from app.core.database import Base, get_db
from app.main import app
from app.models import SellerProfile, User


@pytest.fixture
def seller_client() -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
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


def seller_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "owner_name": "Asha Verma",
        "email": "asha@campusprints.example",
        "mobile": "+91 98765 43210",
        "password": "Seller-password-2026!",
        "confirm_password": "Seller-password-2026!",
        "shop_name": "Campus Prints",
        "shop_description": "Custom apparel and drinkware for campuses.",
        "shop_address": "14 College Road",
        "city": "Jaipur",
        "state": "Rajasthan",
        "pin_code": "302001",
        "years_experience": "YEARS_3_5",
        "business_type": "Proprietorship",
        "gstin": None,
        "gst_registered": False,
        "category_slugs": ["t-shirts", "ceramic-mugs"],
        "accept_seller_agreement": True,
    }
    payload.update(overrides)
    return payload


def test_seller_registers_without_gstin_in_pending_email_state(seller_client) -> None:
    client, sessions = seller_client
    response = client.post("/api/v1/auth/seller/register", json=seller_payload())

    assert response.status_code == 201
    assert response.json()["seller"]["shop_name"] == "Campus Prints"
    assert response.json()["seller"]["status"] == "PENDING_EMAIL_VERIFICATION"
    assert response.json()["seller"]["gstin"] is None
    assert response.json()["seller"]["category_slugs"] == ["t-shirts", "ceramic-mugs"]
    with sessions() as session:
        user = session.scalar(select(User))
        profile = session.scalar(select(SellerProfile))
        assert user is not None and user.role == "SELLER"
        assert profile is not None and profile.gstin is None


def test_seller_registration_validates_required_fields_and_agreement(seller_client) -> None:
    client, _sessions = seller_client
    required_fields = [
        "owner_name", "email", "mobile", "password", "confirm_password", "shop_name",
        "shop_description", "shop_address", "city", "state", "pin_code",
        "years_experience", "business_type", "category_slugs", "accept_seller_agreement",
    ]

    for field in required_fields:
        payload = seller_payload(email=f"{field.replace('_', '')}@example.com")
        payload.pop(field)
        assert client.post("/api/v1/auth/seller/register", json=payload).status_code == 422, field


def test_gstin_and_experience_validation(seller_client) -> None:
    client, _sessions = seller_client

    assert validate_gstin(None) is None
    assert validate_gstin("27abcde1234f1z5") == "27ABCDE1234F1Z5"
    invalid_gst = client.post(
        "/api/v1/auth/seller/register",
        json=seller_payload(email="gst@example.com", gstin="NOT-A-GSTIN"),
    )
    invalid_experience = client.post(
        "/api/v1/auth/seller/register",
        json=seller_payload(email="experience@example.com", years_experience="eleventy years"),
    )

    assert invalid_gst.status_code == 422
    assert invalid_experience.status_code == 422


def test_seller_login_is_role_specific(seller_client) -> None:
    client, _sessions = seller_client
    registered = client.post(
        "/api/v1/auth/seller/register", json=seller_payload(email="seller@example.com")
    )
    assert registered.status_code == 201
    client.cookies.clear()

    login = client.post(
        "/api/v1/auth/seller/login",
        json={"email": "seller@example.com", "password": "Seller-password-2026!"},
    )
    assert login.status_code == 200
    assert login.json()["seller"]["status"] == "PENDING_EMAIL_VERIFICATION"
    assert client.get("/api/v1/auth/seller/me").status_code == 200

    customer = client.post(
        "/api/v1/auth/customer/register",
        json={
            "full_name": "Customer",
            "email": "customer@example.com",
            "password": "Customer-password-2026!",
            "confirm_password": "Customer-password-2026!",
            "accept_terms": True,
        },
    )
    assert customer.status_code == 201
    client.cookies.clear()
    wrong_portal = client.post(
        "/api/v1/auth/seller/login",
        json={"email": "customer@example.com", "password": "Customer-password-2026!"},
    )
    assert wrong_portal.status_code == 401
