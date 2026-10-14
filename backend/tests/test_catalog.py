import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models import Category, Product, ProductCollection


@pytest.fixture
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        with test_session() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    with test_session.begin() as session:
        category = Category(id=str(uuid.uuid4()), name="Apparel", slug="apparel")
        session.add(category)
        session.flush()
        session.add_all([
            Product(
                id=str(uuid.uuid4()), category_id=category.id, slug="custom-t-shirt", name="Custom Cotton T-Shirt",
                description="Cotton tee", starting_price=299, preview_kind="shirt", options=[{"name":"Size","values":["S","M"]}],
                customizable=True, bulk_available=True, featured=True, active=True,
                customization_config={"allow_design_service": True, "modes": ["TEXT", "DESIGN_SERVICE"]},
                price_tiers=[{"min_quantity": 25, "max_quantity": 99, "unit_price": 250, "label": "25-99"}],
            ),
            Product(
                id=str(uuid.uuid4()), category_id=category.id, slug="other-tee", name="Plain Tee",
                description="An uncustomized tee", starting_price=199, preview_kind="shirt", options=[],
                customizable=False, bulk_available=False, featured=False, active=True,
            ),
        ])
        session.add(ProductCollection(id=str(uuid.uuid4()), slug="teams", name="For Teams", kind="recipient", description="Team products", product_slugs=["custom-t-shirt"], active=True))
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_list_products_serializes_catalogue_and_price(client: TestClient) -> None:
    response = client.get("/api/v1/products/")
    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert response.json()["items"][0]["category_name"] == "Apparel"
    assert response.json()["items"][0]["starting_price"] == "299.00"


@pytest.mark.parametrize("query", ["tshirt", "T-Shirt", "shirt", "t", "apparel", "cotton"])
def test_search_matches_partial_name_and_category(client: TestClient, query: str) -> None:
    response = client.get("/api/v1/products/", params={"q": query})
    assert response.status_code == 200
    assert "custom-t-shirt" in [item["slug"] for item in response.json()["items"]]


def test_catalog_filters_are_combinable(client: TestClient) -> None:
    response = client.get("/api/v1/products/", params={"category": "apparel", "customizable": "true"})
    assert response.status_code == 200
    assert [item["slug"] for item in response.json()["items"]] == ["custom-t-shirt"]


def test_get_product_and_missing_product(client: TestClient) -> None:
    response = client.get("/api/v1/products/custom-t-shirt")
    assert response.status_code == 200
    assert response.json()["options"][0] == {"name": "Size", "values": ["S", "M"]}
    missing = client.get("/api/v1/products/not-a-product")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "PRODUCT_NOT_FOUND"


def test_quote_request_validates_quantity_and_creates_inquiry(client: TestClient) -> None:
    payload = {
        "customer_name": "Ravi Tiwari",
        "organization_name": "Sample School",
        "organization_type": "School",
        "email": "buyer@example.com",
        "mobile": "+91 98765 43210",
        "product_slug": "custom-t-shirt",
        "quantity": 500,
        "required_date": "2026-10-15",
        "delivery_location": "Jaipur, Rajasthan",
        "requirements": "Blue house shirts with school logo on front.",
    }
    response = client.post("/api/v1/quotes/", json=payload)
    assert response.status_code == 201
    assert response.json()["status"] == "new"

    invalid = client.post("/api/v1/quotes/", json={**payload, "quantity": 1})
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"

    invalid_date = client.post("/api/v1/quotes/", json={**payload, "required_date": "2026-99-99"})
    assert invalid_date.status_code == 422


def test_backend_calculates_tier_price_and_quote_threshold(client: TestClient) -> None:
    response = client.get("/api/v1/products/custom-t-shirt/price", params={"quantity": 50})
    assert response.status_code == 200
    assert response.json()["unit_price"] == "250"
    assert response.json()["total"] == "12500"
    assert response.json()["savings"] == "2450.00"


def test_collections_and_multi_product_quote(client: TestClient) -> None:
    collections = client.get("/api/v1/collections/")
    assert collections.status_code == 200
    assert collections.json()[0]["product_slugs"] == ["custom-t-shirt"]
    payload = {
        "customer_name": "Ravi Tiwari", "organization_name": "Example Company", "organization_type": "Company",
        "email": "buyer@example.com", "mobile": "+91 98765 43210", "delivery_location": "Jaipur, Rajasthan",
        "requirements": "A coordinated event order with our logo.",
        "items": [
            {"product_slug": "custom-t-shirt", "quantity": 50, "customization_mode": "LOGO"},
            {"product_slug": "custom-t-shirt", "quantity": 100, "customization_mode": "DESIGN_SERVICE"},
        ],
    }
    response = client.post("/api/v1/quotes/", json=payload)
    assert response.status_code == 201


def test_customer_can_submit_design_idea_without_file(client: TestClient) -> None:
    response = client.post("/api/v1/design-requests/", json={
        "product_slug": "custom-t-shirt", "customer_name": "Ravi Tiwari", "customer_email": "ravi@example.com",
        "idea_description": "A black coding club T-shirt with a modern geometric theme.", "quantity": 1,
        "style_preference": "Modern", "preferred_colors": ["black", "white"],
    })
    assert response.status_code == 201
    reference = response.json()["reference"]
    saved = client.get(f"/api/v1/design-requests/{reference}")
    assert saved.status_code == 200
    assert saved.json()["status"] == "SUBMITTED"


def test_admin_catalogue_requires_authentication_and_supports_relational_crud(client: TestClient) -> None:
    assert client.get("/api/v1/admin/products").status_code == 401
    headers = {"X-Admin-Key": "local-development-admin"}
    category = client.post(
        "/api/v1/admin/categories",
        headers=headers,
        json={"name": "Drinkware", "slug": "drinkware", "description": "Cups and bottles"},
    )
    assert category.status_code == 201
    payload = {
        "name": "Studio Photo Mug",
        "slug": "studio-photo-mug",
        "sku": "PRZ-MUG-STUDIO",
        "category_id": category.json()["id"],
        "description": "A photo mug for individual and bulk gifting.",
        "short_description": "Photo-ready ceramic mug.",
        "starting_price": 349,
        "preview_kind": "mug",
        "status": "active",
        "active": True,
        "customizable": True,
        "bulk_available": True,
        "variants": [{
            "sku": "PRZ-MUG-STUDIO-WHITE",
            "colour": "White",
            "size": "325 ml",
            "material": "Ceramic",
            "stock_quantity": 20,
            "active": True,
        }],
        "price_tiers": [
            {"min_quantity": 10, "max_quantity": 24, "unit_price": 299, "label": "10-24"},
            {"min_quantity": 25, "max_quantity": None, "unit_price": 269, "label": "25+"},
        ],
        "print_areas": [{
            "name": "Front",
            "code": "front",
            "position": {"left": 35, "top": 30, "width": 30, "height": 35},
        }],
        "media": [{
            "url": "/images/products/mug.png",
            "alt": "White photo mug",
            "role": "Front",
            "is_primary": True,
        }],
        "customization_config": {
            "modes": ["TEXT", "PHOTO", "DESIGN_SERVICE"],
            "fonts": ["Modern"],
            "max_text_length": 60,
            "allow_design_service": True,
        },
    }
    created = client.post("/api/v1/admin/products", headers=headers, json=payload)
    assert created.status_code == 201, created.text
    assert created.json()["variants"][0]["colour"] == "White"
    assert created.json()["price_tiers"][1]["unit_price"] == 269
    public = client.get("/api/v1/products/studio-photo-mug")
    assert public.status_code == 200
    assert public.json()["print_areas"][0]["code"] == "front"


def test_catalogue_filters_sort_and_pagination_are_database_backed(client: TestClient) -> None:
    response = client.get(
        "/api/v1/products/",
        params={"customizable": "true", "bulk_available": "true", "min_price": 200,
                "max_price": 500, "sort": "price_desc", "page": 1, "page_size": 1},
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["page_size"] == 1
    assert response.json()["items"][0]["slug"] == "custom-t-shirt"


def test_backend_cart_recalculates_price_and_validates_print_area(client: TestClient) -> None:
    product = client.get("/api/v1/products/custom-t-shirt").json()
    created_cart = client.post("/api/v1/carts")
    assert created_cart.status_code == 201
    headers = {"X-Cart-Token": created_cart.json()["token"]}
    invalid = client.post(
        "/api/v1/cart/items",
        headers=headers,
        json={"product_id": product["id"], "quantity": 25,
              "customization": {"customization_mode": "TEXT", "placement": "Sleeve"}},
    )
    assert invalid.status_code == 422
    added = client.post(
        "/api/v1/cart/items",
        headers=headers,
        json={"product_id": product["id"], "quantity": 25,
              "customization": {"customization_mode": "TEXT"}},
    )
    assert added.status_code == 201
    assert added.json()["unit_price"] == 250
    cart = client.get("/api/v1/cart", headers=headers)
    assert cart.status_code == 200
    assert cart.json()["total"] == 6250


def test_product_validation_rejects_overlapping_bulk_tiers(client: TestClient) -> None:
    headers = {"X-Admin-Key": "local-development-admin"}
    category_id = client.get("/api/v1/admin/categories", headers=headers).json()[0]["id"]
    response = client.post(
        "/api/v1/admin/products",
        headers=headers,
        json={
            "name": "Invalid Tiers", "slug": "invalid-tiers", "sku": "INVALID-TIERS",
            "category_id": category_id, "description": "A deliberately invalid product.",
            "starting_price": 100, "price_tiers": [
                {"min_quantity": 10, "max_quantity": 30, "unit_price": 90},
                {"min_quantity": 25, "max_quantity": 50, "unit_price": 80},
            ],
        },
    )
    assert response.status_code == 422
