from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.catalog.demo import is_demo_product
from app.core.database import get_db
from app.models.catalog import Category, Product
from app.models.identity import SellerProfile
from app.schemas.catalog import PriceEstimate, ProductList, ProductRead

router = APIRouter(prefix="/products", tags=["catalog"])


def serialize_product(product: Product) -> dict:
    media = [{"id": i.id, "url": i.url, "alt": i.alt, "role": i.role, "crop": i.crop, "variant_id": i.variant_id, "is_primary": i.is_primary, "sort_order": i.sort_order} for i in sorted(product.images, key=lambda i: (not i.is_primary, i.sort_order))]
    tiers = [{"id": t.id, "min_quantity": t.min_quantity, "max_quantity": t.max_quantity, "unit_price": t.unit_price, "label": t.label} for t in product.bulk_tiers]
    config = dict(product.customization_config or {})
    seller_profile = product.seller.seller_profile if product.seller_id and product.seller else None
    if product.print_areas:
        config["positions"] = [area.name for area in product.print_areas if area.active]
    return {
        **{key: getattr(product, key) for key in ["id", "slug", "name", "description", "starting_price", "customizable", "bulk_available", "featured", "preview_kind", "options", "tags", "collections", "gift_options", "quote_threshold", "sku", "short_description", "compare_at_price", "status", "allow_single_order", "gift_suitable", "business_suitable", "track_inventory", "minimum_quantity", "specifications", "created_at", "updated_at", "category_id", "active"]},
        "category_name": product.category.name,
        "category_slug": product.category.slug,
        "is_demo": is_demo_product(product),
        "seller": ({"id": product.seller_id, "shop_name": seller_profile.shop_name,
                    "city": seller_profile.city, "state": seller_profile.state,
                    "shop_logo_url": seller_profile.shop_logo_url} if seller_profile else None),
        "media": media or product.media,
        "price_tiers": tiers or product.price_tiers,
        "customization_config": config,
        "variants": [{key: getattr(v, key) for key in ["id", "sku", "colour", "size", "material", "price_adjustment", "stock_quantity", "active"]} for v in product.variants],
        "mockups": [{key: getattr(v, key) for key in ["id", "variant_id", "view", "colour", "image_url", "sort_order"]} for v in product.mockups],
        "print_areas": [{key: getattr(v, key) for key in ["id", "name", "code", "description", "view", "position", "physical_width", "physical_height", "unit", "target_dpi", "bleed", "safe_margin", "active"]} for v in product.print_areas],
    }


@router.get("/", response_model=ProductList)
def list_products(
    q: str | None = Query(default=None, max_length=100), category: str | None = None,
    customizable: bool | None = None, bulk_available: bool | None = None, featured: bool | None = None,
    gift: bool | None = None, business: bool | None = None, single: bool | None = None,
    min_price: Decimal | None = Query(default=None, ge=0), max_price: Decimal | None = Query(default=None, ge=0),
    colour: str | None = None, size: str | None = None, material: str | None = None,
    available: bool | None = None, max_moq: int | None = Query(default=None, ge=1), mode: str | None = None,
    sort: str = Query(default="recommended", pattern="^(recommended|price_asc|price_desc|newest)$"),
    page: int = Query(default=1, ge=1), page_size: int = Query(default=24, ge=1, le=100),
    db: Session = Depends(get_db),
) -> ProductList:
    from sqlalchemy import func, or_

    from app.models import ProductVariant
    seller_is_active = Product.seller_id.is_(None) | Product.seller_id.in_(
        select(SellerProfile.user_id).where(SellerProfile.status == "ACTIVE")
    )
    public_lifecycle = (Product.seller_id.is_(None) & (Product.status == "active")) | (
        Product.seller_id.is_not(None) & (Product.status == "PUBLISHED")
    )
    statement = select(Product).options(joinedload(Product.category)).where(
        Product.active.is_(True), public_lifecycle, seller_is_active, Product.category.has(active=True)
    )
    if category:
        statement = statement.where(Product.category.has(or_(Category.slug == category, Category.name == category)))
    for value, column in [(customizable, Product.customizable), (bulk_available, Product.bulk_available), (featured, Product.featured), (gift, Product.gift_suitable), (business, Product.business_suitable), (single, Product.allow_single_order)]:
        if value is not None:
            statement = statement.where(column.is_(value))
    if min_price is not None: statement = statement.where(Product.starting_price >= min_price)
    if max_price is not None: statement = statement.where(Product.starting_price <= max_price)
    if max_moq is not None: statement = statement.where(Product.minimum_quantity <= max_moq)
    for value, column in [(colour, ProductVariant.colour), (size, ProductVariant.size), (material, ProductVariant.material)]:
        if value: statement = statement.where(Product.variants.any((column == value) & ProductVariant.active.is_(True)))
    if available: statement = statement.where(or_(Product.track_inventory.is_(False), Product.variants.any((ProductVariant.stock_quantity > 0) & ProductVariant.active.is_(True))))
    if mode: statement = statement.where(Product.customization_config["modes"].as_string().contains(mode))
    if q:
        from sqlalchemy import String, cast

        normalized = q.lower().replace("tshirt", "t shirt").replace("idcard", "id card")
        for word in normalized.replace("-", " ").split():
            term = f"%{word.replace(chr(92), chr(92) * 2).replace('%', chr(92) + '%').replace('_', chr(92) + '_')}%"
            statement = statement.where(or_(
                Product.name.ilike(term, escape="\\"),
                Product.description.ilike(term, escape="\\"),
                Product.short_description.ilike(term, escape="\\"),
                Product.sku.ilike(term, escape="\\"),
                cast(Product.tags, String).ilike(term, escape="\\"),
                Product.category.has(Category.name.ilike(term, escape="\\")),
            ))
    total = db.scalar(select(func.count()).select_from(statement.subquery()))
    ordering = {"recommended": Product.sort_order, "price_asc": Product.starting_price, "price_desc": Product.starting_price.desc(), "newest": Product.created_at.desc()}[sort]
    products = db.scalars(statement.order_by(ordering, Product.name).offset((page-1)*page_size).limit(page_size)).unique()
    return ProductList(items=[serialize_product(p) for p in products], total=total, page=page, page_size=page_size)


@router.get("/{slug}/price", response_model=PriceEstimate)
def estimate_price(slug: str, quantity: int = Query(ge=1, le=1_000_000), variant_id: str | None = None, mode: str | None = None, db: Session = Depends(get_db)) -> PriceEstimate:
    from app.catalog.pricing import calculate_price
    product = db.scalar(select(Product).where(
        Product.slug == slug,
        Product.active.is_(True),
        ((Product.seller_id.is_(None) & (Product.status == "active")) |
         (Product.seller_id.in_(select(SellerProfile.user_id).where(SellerProfile.status == "ACTIVE")) &
          (Product.status == "PUBLISHED"))),
    ))
    if product is None:
        raise HTTPException(status_code=404, detail="The requested product does not exist.")
    if is_demo_product(product):
        raise HTTPException(status_code=409, detail="Demo products are previews and cannot be priced for purchase.")
    return PriceEstimate(**calculate_price(product, quantity, variant_id, {"customization_mode": mode} if mode else {}))


@router.get("/{slug}", response_model=ProductRead)
def get_product(slug: str, db: Session = Depends(get_db)) -> dict:
    product = db.scalar(
        select(Product).options(joinedload(Product.category)).where(
            Product.slug == slug,
            Product.active.is_(True),
            ((Product.seller_id.is_(None) & (Product.status == "active")) |
             (Product.seller_id.in_(select(SellerProfile.user_id).where(SellerProfile.status == "ACTIVE")) &
              (Product.status == "PUBLISHED"))),
        )
    )
    if product is None:
        raise HTTPException(status_code=404, detail={"code": "PRODUCT_NOT_FOUND", "message": "The requested product does not exist."})
    return serialize_product(product)
