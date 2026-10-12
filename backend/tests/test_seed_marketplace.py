from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

import seed as marketplace_seed
from app.core.database import Base
from app.models import (
    Product,
    ProductMockup,
    Promotion,
    SellerProfile,
    User,
)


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


def test_seed_refuses_non_development_environments(monkeypatch) -> None:
    monkeypatch.setattr(marketplace_seed.settings, "app_env", "production")
    try:
        marketplace_seed.seed()
    except RuntimeError as error:
        assert "APP_ENV=development" in str(error)
    else:
        raise AssertionError("Production seed guard did not refuse demo data")
