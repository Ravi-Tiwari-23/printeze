import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.catalog.router import serialize_product
from app.core.database import get_db
from app.models import Product, SellerProfile, User

router = APIRouter(prefix="/stores", tags=["seller-storefronts"])


def shop_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


@router.get("/{seller_reference}")
def read_storefront(seller_reference: str, db: Session = Depends(get_db)) -> dict:
    profiles = list(db.scalars(select(SellerProfile).where(SellerProfile.status == "ACTIVE")))
    profile = next((item for item in profiles if item.user_id == seller_reference
                    or shop_slug(item.shop_name) == seller_reference), None)
    if profile is None:
        raise HTTPException(404, {"code": "STOREFRONT_NOT_FOUND", "message": "Seller storefront not found."})
    seller = db.get(User, profile.user_id)
    products = list(db.scalars(select(Product).where(
        Product.seller_id == profile.user_id,
        Product.status == "PUBLISHED",
        Product.active.is_(True),
    ).order_by(Product.sort_order, Product.name)))
    return {
        "seller": {"id": seller.id, "slug": shop_slug(profile.shop_name),
                   "shop_name": profile.shop_name, "description": profile.shop_description,
                   "city": profile.city, "state": profile.state,
                   "shop_logo_url": profile.shop_logo_url},
        "products": [serialize_product(product) for product in products],
        "total": len(products),
    }
