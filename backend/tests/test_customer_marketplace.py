from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.rate_limit import login_limiter
from app.core.database import Base, get_db
from app.main import app
from app.models import Category, Order, OrderItem, Product, User


@pytest.fixture
def marketplace_client() -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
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


def register(client: TestClient, email: str, name: str = "Ravi Customer") -> dict[str, str]:
    response = client.post("/api/v1/auth/customer/register", json={
        "full_name": name,
        "email": email,
        "password": "Longer-password-2026!",
        "confirm_password": "Longer-password-2026!",
        "accept_terms": True,
    })
    assert response.status_code == 201
    return {"X-CSRF-Token": response.json()["csrf_token"]}


def test_customer_profile_and_addresses_are_editable_and_owner_scoped(marketplace_client) -> None:
    client, _sessions = marketplace_client
    first_headers = register(client, "first@example.com")

    profile = client.patch("/api/v1/account/profile", headers=first_headers, json={
        "full_name": "Ravi Updated", "mobile": "+91 98765 43210",
    })
    assert profile.status_code == 200
    assert profile.json()["full_name"] == "Ravi Updated"
    address = client.post("/api/v1/account/addresses", headers=first_headers, json={
        "label": "Home", "recipient_name": "Ravi Updated", "phone": "9876543210",
        "line1": "14 College Road", "line2": "Malviya Nagar", "city": "Jaipur",
        "state": "Rajasthan", "postcode": "302001", "is_default": True,
    })
    assert address.status_code == 201
    address_id = address.json()["id"]
    assert client.get("/api/v1/account/addresses").json()["items"][0]["is_default"] is True

    assert client.post("/api/v1/auth/customer/logout", headers=first_headers).status_code == 204
    second_headers = register(client, "second@example.com", "Second Customer")
    assert client.patch(f"/api/v1/account/addresses/{address_id}", headers=second_headers, json={
        "label": "Stolen", "recipient_name": "Second", "phone": "9876543210",
        "line1": "15 Different Road", "line2": "", "city": "Delhi",
        "state": "Delhi", "postcode": "110001", "is_default": False,
    }).status_code == 404
    assert client.delete(f"/api/v1/account/addresses/{address_id}", headers=second_headers).status_code == 404
    assert client.get("/api/v1/account/addresses").json() == {"items": []}


def seed_product(sessions: sessionmaker[Session]) -> Product:
    with sessions() as db:
        category = Category(name="T-Shirts", slug="t-shirts", active=True)
        product = Product(
            category=category, slug="premium-custom-tee", name="Premium Custom T-Shirt",
            description="Heavyweight cotton tee", short_description="Cotton tee",
            starting_price=549, preview_kind="image", status="active", active=True,
            specifications={"Material": "Cotton", "Fit": "Unisex"},
        )
        db.add(product)
        db.commit()
        db.refresh(product)
        return product


def test_wishlist_persists_merges_guests_and_is_owner_scoped(marketplace_client) -> None:
    client, sessions = marketplace_client
    product = seed_product(sessions)
    first_headers = register(client, "wishlist@example.com")

    created = client.post(f"/api/v1/account/wishlist/items/{product.id}", headers=first_headers)
    assert created.status_code == 201
    assert client.post(f"/api/v1/account/wishlist/items/{product.id}", headers=first_headers).status_code == 201
    merged = client.post("/api/v1/account/wishlist/merge", headers=first_headers, json={"product_ids": [product.id, product.id]})
    assert merged.status_code == 200
    assert [item["product"]["slug"] for item in merged.json()["items"]] == ["premium-custom-tee"]

    assert client.post("/api/v1/auth/customer/logout", headers=first_headers).status_code == 204
    second_headers = register(client, "other-wishlist@example.com")
    assert client.get("/api/v1/account/wishlist").json() == {"items": [], "count": 0}
    assert client.delete(f"/api/v1/account/wishlist/items/{product.id}", headers=second_headers).status_code == 404


def test_only_verified_purchases_can_create_genuine_reviews(marketplace_client) -> None:
    client, sessions = marketplace_client
    product = seed_product(sessions)
    headers = register(client, "reviewer@example.com")
    with sessions() as db:
        user = db.scalar(__import__("sqlalchemy").select(User).where(User.email == "reviewer@example.com"))
        user.email_verified = True
        db.commit()

    rejected = client.post(f"/api/v1/products/{product.id}/reviews", headers=headers, json={"rating": 5, "title": "Excellent", "body": "Print quality was excellent."})
    assert rejected.status_code == 403

    with sessions() as db:
        user = db.scalar(__import__("sqlalchemy").select(User).where(User.email == "reviewer@example.com"))
        order = Order(cart_id="00000000-0000-0000-0000-000000000001", customer_id=user.id, status="confirmed", customer={}, total=549, payment_status="PAID")
        db.add(order); db.flush()
        db.add(OrderItem(order_id=order.id, product_id=product.id, quantity=1, unit_price=549, snapshot={}, pricing_snapshot={}))
        db.commit()
    accepted = client.post(f"/api/v1/products/{product.id}/reviews", headers=headers, json={"rating": 5, "title": "Excellent", "body": "Print quality was excellent."})
    assert accepted.status_code == 201
    engagement = client.get(f"/api/v1/products/{product.slug}/engagement").json()
    assert engagement["review_count"] == 1
    assert engagement["average_rating"] == 5
    assert engagement["reviews"][0]["verified_purchase"] is True

