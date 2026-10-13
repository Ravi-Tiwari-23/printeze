from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models import (
    Cart,
    Category,
    EmailDelivery,
    Order,
    OrderItem,
    PrintJob,
    Product,
    ProductVariant,
)


@pytest.fixture
def dashboard_client() -> Generator[tuple[TestClient, sessionmaker], None, None]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)

    def override_db():
        with sessions() as session:
            yield session

    with sessions.begin() as db:
        db.add_all([Category(name="T-shirts", slug="t-shirts"), Category(name="Mugs", slug="mugs")])
    app.dependency_overrides[get_db] = override_db
    with TestClient(app, base_url="https://testserver") as client:
        yield client, sessions
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)


def register_and_verify(client: TestClient, sessions: sessionmaker, email: str, shop_name: str) -> str:
    response = client.post("/api/v1/auth/seller/register", json={
        "owner_name": "Dashboard Owner", "email": email, "mobile": "9876543210",
        "password": "Seller-password-2026!", "confirm_password": "Seller-password-2026!",
        "shop_name": shop_name, "shop_description": "A dashboard test printing business",
        "shop_address": "14 College Road", "city": "Jaipur", "state": "Rajasthan",
        "pin_code": "302001", "years_experience": "YEARS_3_5",
        "business_type": "Proprietorship", "category_slugs": ["t-shirts"],
        "accept_seller_agreement": True,
    })
    with sessions() as db:
        delivery = db.scalar(
            select(EmailDelivery)
            .where(EmailDelivery.recipient == email, EmailDelivery.template == "seller_verify")
            .order_by(EmailDelivery.created_at.desc())
        )
        token = delivery.decrypted_payload()["token"]
    assert client.post("/api/v1/auth/verify", json={"token": token}).status_code == 200
    return response.json()["seller"]["id"]


def test_dashboard_requires_an_approved_active_seller(dashboard_client) -> None:
    client, sessions = dashboard_client
    register_and_verify(client, sessions, "pending@example.com", "Pending Prints")

    response = client.get("/api/v1/seller/dashboard")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "SELLER_NOT_ACTIVE"


def test_dashboard_returns_only_current_seller_live_counts(dashboard_client) -> None:
    client, sessions = dashboard_client
    first_id = register_and_verify(client, sessions, "first@example.com", "First Prints")
    admin = {"X-Admin-Key": "local-development-admin"}
    assert client.post(f"/api/v1/admin/sellers/{first_id}/approve", headers=admin).status_code == 200
    register_and_verify(client, sessions, "second@example.com", "Second Prints")

    assert client.post(
        "/api/v1/auth/seller/login",
        json={"email": "first@example.com", "password": "Seller-password-2026!"},
    ).status_code == 200
    response = client.get("/api/v1/seller/dashboard")

    assert response.status_code == 200
    assert response.json() == {
        "shop_name": "First Prints",
        "seller_status": "ACTIVE",
        "products": {"total": 0, "draft": 0, "pending_review": 0, "published": 0, "archived": 0},
        "orders": {"total": 0, "awaiting_action": 0, "in_production": 0},
        "print_jobs": {"total": 0, "queued": 0, "in_progress": 0},
        "low_stock_variants": 0,
        "categories": {"approved": 1, "requested": 0},
    }


def test_seller_orders_dashboard_and_inventory_are_live_and_owner_scoped(dashboard_client) -> None:
    client, sessions = dashboard_client
    first_id = register_and_verify(client, sessions, "orders@example.com", "Order Prints")
    admin = {"X-Admin-Key": "local-development-admin"}
    assert client.post(f"/api/v1/admin/sellers/{first_id}/approve", headers=admin).status_code == 200

    with sessions.begin() as db:
        category = db.scalar(select(Category).where(Category.slug == "t-shirts"))
        product = Product(
            seller_id=first_id, category_id=category.id, slug="seller-order-shirt", name="Seller order shirt",
            description="A seller owned custom shirt", starting_price=499, preview_kind="shirt",
            status="PUBLISHED", active=True, track_inventory=True,
        )
        db.add(product); db.flush()
        db.add(ProductVariant(product_id=product.id, sku="ORDER-S", size="S", stock_quantity=3, active=True))
        cart = Cart(token_hash="seller-order-cart")
        db.add(cart); db.flush()
        order = Order(cart_id=cart.id, status="confirmed", customer={"city": "Jaipur", "postcode": "302001"}, total=998, payment_status="PAID")
        db.add(order); db.flush()
        line = OrderItem(order_id=order.id, product_id=product.id, seller_id=first_id, quantity=2, unit_price=499, snapshot={"name": product.name, "slug": product.slug}, pricing_snapshot={})
        db.add(line); db.flush()
        db.add(PrintJob(order_id=order.id, order_item_id=line.id, seller_id=first_id, product_id=product.id,
                        status="NEW", quantity=2, product_snapshot=line.snapshot, pricing_snapshot={}))

    login = client.post("/api/v1/auth/seller/login", json={"email": "orders@example.com", "password": "Seller-password-2026!"})
    assert login.status_code == 200
    orders = client.get("/api/v1/seller/orders")
    assert orders.status_code == 200
    assert orders.json()["total"] == 1
    assert orders.json()["items"][0]["product_name"] == "Seller order shirt"
    dashboard = client.get("/api/v1/seller/dashboard").json()
    assert dashboard["orders"] == {"total": 1, "awaiting_action": 1, "in_production": 0}
    assert dashboard["low_stock_variants"] == 1
