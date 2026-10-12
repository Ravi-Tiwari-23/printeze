from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models import (
    AuditEvent,
    Category,
    EmailDelivery,
    Notification,
    SellerCategory,
    SellerProfile,
)


@pytest.fixture
def approval_client() -> Generator[tuple[TestClient, sessionmaker], None, None]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    def override_db():
        with sessions() as session: yield session
    with sessions.begin() as db:
        db.add(Category(name="T-shirts", slug="t-shirts"))
    app.dependency_overrides[get_db] = override_db
    with TestClient(app, base_url="https://testserver") as client:
        yield client, sessions
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)


def create_verified_seller(client: TestClient, sessions: sessionmaker) -> str:
    response = client.post("/api/v1/auth/seller/register", json={
        "owner_name": "Asha", "email": "approval@example.com", "mobile": "9876543210",
        "password": "Seller-password-2026!", "confirm_password": "Seller-password-2026!",
        "shop_name": "Approval Prints", "shop_description": "Approval print manufacturer",
        "shop_address": "14 College Road", "city": "Jaipur", "state": "Rajasthan",
        "pin_code": "302001", "years_experience": "YEARS_3_5",
        "business_type": "Proprietorship", "category_slugs": ["t-shirts"],
        "accept_seller_agreement": True,
    })
    with sessions() as db:
        delivery = db.scalar(select(EmailDelivery).where(EmailDelivery.template == "seller_verify"))
        token = delivery.decrypted_payload()["token"]
    assert client.post("/api/v1/auth/verify", json={"token": token}).status_code == 200
    return response.json()["seller"]["id"]


def test_admin_approval_activates_seller_and_categories(approval_client) -> None:
    client, sessions = approval_client
    seller_id = create_verified_seller(client, sessions)
    headers = {"X-Admin-Key": "local-development-admin"}
    response = client.post(f"/api/v1/admin/sellers/{seller_id}/approve", headers=headers)

    assert response.status_code == 200
    assert response.json()["status"] == "ACTIVE"
    assert response.json()["approved_categories"] == ["t-shirts"]
    assert client.get("/api/v1/admin/sellers", headers=headers).status_code == 200


def test_reject_suspend_restore_are_audited_and_notified(approval_client) -> None:
    client, sessions = approval_client
    seller_id = create_verified_seller(client, sessions)
    headers = {"X-Admin-Key": "local-development-admin"}
    rejected = client.post(
        f"/api/v1/admin/sellers/{seller_id}/reject", headers=headers,
        json={"reason": "Business details could not be verified."},
    )
    assert rejected.status_code == 200 and rejected.json()["status"] == "REJECTED"
    assert client.post(f"/api/v1/admin/sellers/{seller_id}/restore", headers=headers).status_code == 200
    assert client.post(f"/api/v1/admin/sellers/{seller_id}/suspend", headers=headers, json={"reason": "Policy review"}).status_code == 200
    with sessions() as db:
        assert db.scalar(select(AuditEvent)) is not None
        assert db.scalar(select(Notification)) is not None
        assert db.scalar(select(SellerProfile)).status == "SUSPENDED"
        assert db.scalar(select(SellerCategory)).status == "APPROVED"

