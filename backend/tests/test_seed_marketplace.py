import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

import seed as marketplace_seed
from app.catalog.cart import CartInput, read_cart, validate_item
from app.catalog.product_admin import duplicate_product
from app.catalog.quotes import request_quote
from app.catalog.router import serialize_product
from app.core.database import Base
from app.models import (
    BulkInquiry,
    Cart,
    CartItem,
    Product,
    ProductMockup,
    Promotion,
    SellerProfile,
    User,
)
from app.schemas.quotes import QuoteRequest


def test_development_seed_is_idempotent_and_builds_realistic_marketplace(monkeypatch) -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    monkeypatch.setattr(marketplace_seed, "SessionLocal", sessions)
    monkeypatch.setattr(marketplace_seed.settings, "app_env", "development")

    marketplace_seed.seed()
    with sessions() as db:
        first_counts = (
            db.scalar(select(func.count(Product.id))),
            db.scalar(select(func.count(User.id)).where(User.role == "SELLER")),
            db.scalar(select(func.count(ProductMockup.id))),
            db.scalar(select(func.count(Promotion.id))),
        )
    marketplace_seed.seed()

    with sessions() as db:
        second_counts = (
            db.scalar(select(func.count(Product.id))),
            db.scalar(select(func.count(User.id)).where(User.role == "SELLER")),
            db.scalar(select(func.count(ProductMockup.id))),
            db.scalar(select(func.count(Promotion.id))),
        )
        assert second_counts == first_counts
        assert second_counts[0] == len(marketplace_seed.PRODUCTS)
        assert second_counts[1:] == (4, len(marketplace_seed.PRODUCTS) * 2, 4)
        assert set(db.scalars(select(SellerProfile.shop_name))) == {
            "Printezy Official", "Campus Prints", "PrintCraft Studio", "Corporate Print Hub"
        }
        products = list(db.scalars(select(Product)))
        assert all(product.seller_id and product.status == "PUBLISHED" for product in products)
        assert {"custom-t-shirt", "magic-mug", "college-fest-t-shirts", "corporate-polo-t-shirts"} <= {
            product.slug for product in products
        }
        assert all(product.variants and product.print_areas and product.bulk_tiers for product in products)
        assert not ({"ratings", "testimonials"} & set(Base.metadata.tables))
        example = products[0]
        assert serialize_product(example)["is_demo"] is True
        with pytest.raises(HTTPException) as rejected:
            validate_item(CartInput(product_id=example.id, quantity=1), db)
        assert rejected.value.status_code == 409
        old_cart = Cart(token_hash="0" * 64)
        db.add(old_cart)
        db.flush()
        db.add(CartItem(cart_id=old_cart.id, product_id=example.id, quantity=1, unit_price=example.starting_price, customization={}))
        db.flush()
        db.refresh(old_cart)
        summary = read_cart(old_cart, db)
        assert summary["items"][0]["is_demo"] is True
        assert summary["total"] == 0


def test_seed_refuses_non_development_environments(monkeypatch) -> None:
    monkeypatch.setattr(marketplace_seed.settings, "app_env", "production")
    try:
        marketplace_seed.seed()
    except RuntimeError as error:
        assert "APP_ENV=development" in str(error)
    else:
        raise AssertionError("Production seed guard did not refuse demo data")


def test_admin_duplicate_of_demo_stays_nonpurchasable(monkeypatch) -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    monkeypatch.setattr(marketplace_seed, "SessionLocal", sessions)
    monkeypatch.setattr(marketplace_seed.settings, "app_env", "development")
    marketplace_seed.seed()

    with sessions() as db:
        duplicate = duplicate_product("custom-t-shirt", db)
        copied = db.get(Product, duplicate["id"])
        copied.status = "active"
        copied.active = True
        db.flush()
        assert serialize_product(copied)["is_demo"] is True
        with pytest.raises(HTTPException) as rejected:
            validate_item(CartInput(product_id=copied.id, quantity=1), db)
        assert rejected.value.status_code == 409


def test_demo_product_cannot_create_a_bulk_quote(monkeypatch) -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    monkeypatch.setattr(marketplace_seed, "SessionLocal", sessions)
    monkeypatch.setattr(marketplace_seed.settings, "app_env", "development")
    marketplace_seed.seed()

    with sessions() as db:
        payload = QuoteRequest(
            customer_name="Example Buyer", organization_name="Example School", organization_type="School",
            email="buyer@example.com", mobile="+91 98765 43210", delivery_location="Jaipur, Rajasthan",
            requirements="Requesting a bulk printing estimate for an event.",
            items=[{"product_slug": "custom-t-shirt", "quantity": 50}],
        )
        with pytest.raises(HTTPException) as rejected:
            request_quote(payload, db)
        assert rejected.value.status_code == 409
        assert db.scalar(select(func.count(BulkInquiry.id))) == 0
