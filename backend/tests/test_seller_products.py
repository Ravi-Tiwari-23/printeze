from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.security import token_digest
from app.core.database import Base, get_db
from app.main import app
from app.models import AuthSession, Category, SellerCategory, SellerProfile, User


@pytest.fixture
def product_client() -> Generator[tuple[TestClient, sessionmaker, dict], None, None]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)

    def override_db():
        with sessions() as session:
            yield session

    identities = {}
    with sessions.begin() as db:
        approved = Category(name="T-shirts", slug="t-shirts")
        blocked = Category(name="Mugs", slug="mugs")
        db.add_all([approved, blocked])
        db.flush()
        for number in (1, 2):
            user = User(email=f"seller{number}@example.com", password_digest="unused", role="SELLER", email_verified=True)
            user.seller_profile = SellerProfile(
                owner_name=f"Owner {number}", mobile="9876543210", shop_name=f"Shop {number}",
                shop_description="Seller product test shop", shop_address="14 College Road",
                city="Jaipur", state="Rajasthan", pin_code="302001", years_experience="YEARS_3_5",
                business_type="Proprietorship", requested_category_slugs=["t-shirts"], status="ACTIVE",
            )
            db.add(user)
            db.flush()
            raw_token, raw_csrf = f"session-{number}", f"csrf-{number}"
            db.add(AuthSession(
                user_id=user.id, token_digest=token_digest(raw_token), csrf_digest=token_digest(raw_csrf),
                session_version=1, expires_at=datetime.now(UTC) + timedelta(days=1),
            ))
            db.add(SellerCategory(seller_id=user.id, category_id=approved.id, status="APPROVED"))
            identities[number] = {"id": user.id, "token": raw_token, "csrf": raw_csrf}
        identities["approved_category"] = approved.id
        identities["blocked_category"] = blocked.id
    app.dependency_overrides[get_db] = override_db
    with TestClient(app, base_url="https://testserver") as client:
        yield client, sessions, identities
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)


def authenticate(client: TestClient, identity: dict) -> dict:
    client.cookies.set("printeze_session", identity["token"])
    return {"X-CSRF-Token": identity["csrf"]}


def payload(category_id: str, slug: str = "team-shirt") -> dict:
    return {
        "name": "Team shirt", "slug": slug, "category_id": category_id,
        "description": "Custom printed team shirt", "starting_price": "299.00",
        "preview_kind": "shirt", "minimum_quantity": 1,
    }


def test_product_requires_an_approved_category_and_scopes_ownership(product_client) -> None:
    client, _sessions, identities = product_client
    headers = authenticate(client, identities[1])
    denied = client.post(
        "/api/v1/seller/products", headers=headers, json=payload(identities["blocked_category"], "mug")
    )
    assert denied.status_code == 422
    created = client.post(
        "/api/v1/seller/products", headers=headers, json=payload(identities["approved_category"])
    )
    assert created.status_code == 201
    assert created.json()["status"] == "DRAFT"

    authenticate(client, identities[2])
    assert client.get(f"/api/v1/seller/products/{created.json()['id']}").status_code == 404
    assert client.get("/api/v1/seller/products").json()["total"] == 0


def test_product_lifecycle_duplicate_archive_and_public_visibility(product_client) -> None:
    client, _sessions, identities = product_client
    headers = authenticate(client, identities[1])
    product = client.post(
        "/api/v1/seller/products", headers=headers, json=payload(identities["approved_category"])
    ).json()
    duplicate = client.post(f"/api/v1/seller/products/{product['id']}/duplicate", headers=headers)
    assert duplicate.status_code == 201
    assert duplicate.json()["status"] == "DRAFT"
    assert client.get(f"/api/v1/products/{product['slug']}").status_code == 404

    submitted = client.post(f"/api/v1/seller/products/{product['id']}/submit", headers=headers)
    assert submitted.json()["status"] == "PENDING_REVIEW"
    approved = client.post(
        f"/api/v1/admin/seller-products/{product['id']}/approve",
        headers={"X-Admin-Key": "local-development-admin"},
    )
    assert approved.json()["status"] == "PUBLISHED"
    assert client.get(f"/api/v1/products/{product['slug']}").status_code == 200
    assert client.delete(f"/api/v1/seller/products/{product['id']}", headers=headers).json() == {"archived": True}
    assert client.get(f"/api/v1/products/{product['slug']}").status_code == 404
