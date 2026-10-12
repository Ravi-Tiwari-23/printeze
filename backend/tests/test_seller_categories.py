from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.rate_limit import login_limiter
from app.core.database import Base, get_db
from app.main import app
from app.marketplace.taxonomy import CATEGORY_TAXONOMY, ensure_category_taxonomy
from app.models import Category


@pytest.fixture
def category_client() -> Generator[TestClient, None, None]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)

    def override_db():
        with sessions() as session:
            yield session

    with sessions.begin() as db:
        apparel = Category(name="Apparel", slug="apparel")
        drinkware = Category(name="Drinkware", slug="drinkware")
        db.add_all([apparel, drinkware])
        db.flush()
        db.add_all([
            Category(name="T-shirts", slug="t-shirts", parent_id=apparel.id),
            Category(name="Ceramic mugs", slug="ceramic-mugs", parent_id=drinkware.id),
            Category(name="Magic mugs", slug="magic-mugs", parent_id=drinkware.id),
        ])
    app.dependency_overrides[get_db] = override_db
    login_limiter.clear()
    with TestClient(app, base_url="https://testserver") as client:
        yield client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)


def register_seller(client: TestClient) -> str:
    response = client.post("/api/v1/auth/seller/register", json={
        "owner_name": "Asha", "email": "categories@example.com", "mobile": "9876543210",
        "password": "Seller-password-2026!", "confirm_password": "Seller-password-2026!",
        "shop_name": "Category Prints", "shop_description": "Category print manufacturer",
        "shop_address": "14 College Road", "city": "Jaipur", "state": "Rajasthan",
        "pin_code": "302001", "years_experience": "YEARS_3_5",
        "business_type": "Proprietorship", "category_slugs": ["t-shirts", "ceramic-mugs"],
        "accept_seller_agreement": True,
    })
    assert response.status_code == 201
    return response.json()["csrf_token"]


def test_registration_creates_pending_category_memberships(category_client) -> None:
    csrf = register_seller(category_client)
    response = category_client.get("/api/v1/seller/categories")

    assert response.status_code == 200
    assert [(item["slug"], item["status"]) for item in response.json()["selected"]] == [
        ("ceramic-mugs", "REQUESTED"), ("t-shirts", "REQUESTED")
    ]
    request = category_client.post(
        "/api/v1/seller/categories/requests",
        headers={"X-CSRF-Token": csrf}, json={"category_slugs": ["magic-mugs"]},
    )
    assert request.status_code == 201
    assert request.json()["selected"][-1]["slug"] == "t-shirts"


def test_unknown_or_empty_categories_are_rejected(category_client) -> None:
    csrf = register_seller(category_client)
    assert category_client.post(
        "/api/v1/seller/categories/requests", headers={"X-CSRF-Token": csrf},
        json={"category_slugs": []},
    ).status_code == 422
    missing = category_client.post(
        "/api/v1/seller/categories/requests", headers={"X-CSRF-Token": csrf},
        json={"category_slugs": ["not-real"]},
    )
    assert missing.status_code == 422


def test_seeded_category_hierarchy_is_complete_and_stable() -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    with sessions.begin() as db:
        first = ensure_category_taxonomy(db)
        original_ids = {slug: category.id for slug, category in first.items()}
        second = ensure_category_taxonomy(db)

        assert len([category for category in first.values() if category.parent_id is None]) == 7
        assert len(first) == len(CATEGORY_TAXONOMY) + sum(len(group[1]) for group in CATEGORY_TAXONOMY.values())
        assert {slug: category.id for slug, category in second.items()} == original_ids

