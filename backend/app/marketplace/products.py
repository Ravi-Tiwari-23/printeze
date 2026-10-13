from decimal import Decimal
from enum import StrEnum
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.auth.dependencies import require_active_seller, require_csrf
from app.catalog.admin import require_admin
from app.catalog.router import serialize_product
from app.core.database import get_db
from app.models import AuditEvent, Category, Product, SellerCategory, User

router = APIRouter(prefix="/seller/products", tags=["seller-products"])
moderation_router = APIRouter(
    prefix="/admin/seller-products", tags=["seller-product-moderation"], dependencies=[Depends(require_admin)]
)


class ProductLifecycle(StrEnum):
    DRAFT = "DRAFT"
    PENDING_REVIEW = "PENDING_REVIEW"
    PUBLISHED = "PUBLISHED"
    REJECTED = "REJECTED"
    ARCHIVED = "ARCHIVED"


class SellerProductInput(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=160)
    category_id: str
    description: str = Field(min_length=10, max_length=20000)
    short_description: str = Field(default="", max_length=300)
    starting_price: Decimal = Field(gt=0, le=10000000)
    preview_kind: str = Field(default="mug", pattern="^(mug|shirt|cap|id-card|magazine|flyer)$")
    minimum_quantity: int = Field(default=1, ge=1)
    customizable: bool = True
    bulk_available: bool = True


class ModerationDecision(BaseModel):
    reason: str = Field(default="", max_length=1000)


def owned_product(db: Session, seller_id: str, product_id: str) -> Product:
    product = db.scalar(
        select(Product)
        .options(joinedload(Product.category))
        .where(Product.id == product_id, Product.seller_id == seller_id)
    )
    if product is None:
        raise HTTPException(404, {"code": "PRODUCT_NOT_FOUND", "message": "Product not found."})
    return product


def approved_category(db: Session, seller_id: str, category_id: str) -> Category:
    category = db.scalar(
        select(Category)
        .join(SellerCategory, SellerCategory.category_id == Category.id)
        .where(
            Category.id == category_id,
            Category.active.is_(True),
            SellerCategory.seller_id == seller_id,
            SellerCategory.status == "APPROVED",
        )
    )
    if category is None:
        raise HTTPException(
            422, {"code": "CATEGORY_NOT_APPROVED", "message": "Select one of your approved categories."}
        )
    return category


def apply_input(product: Product, payload: SellerProductInput, db: Session, seller_id: str) -> None:
    approved_category(db, seller_id, payload.category_id)
    for key, value in payload.model_dump().items():
        setattr(product, key, value)
    product.active = False


@router.get("")
def list_seller_products(
    user: User = Depends(require_active_seller), db: Session = Depends(get_db)
) -> dict:
    products = db.scalars(
        select(Product)
        .options(joinedload(Product.category))
        .where(Product.seller_id == user.id)
        .order_by(Product.updated_at.desc())
    ).unique()
    items = [serialize_product(product) for product in products]
    return {"items": items, "total": len(items)}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_seller_product(
    payload: SellerProductInput,
    _csrf=Depends(require_csrf),
    user: User = Depends(require_active_seller),
    db: Session = Depends(get_db),
) -> dict:
    if db.scalar(select(Product.id).where(Product.slug == payload.slug)):
        raise HTTPException(409, {"code": "SLUG_IN_USE", "message": "Product slug already exists."})
    product = Product(seller_id=user.id, status=ProductLifecycle.DRAFT.value)
    apply_input(product, payload, db, user.id)
    db.add(product)
    db.commit()
    return serialize_product(product)


@router.get("/{product_id}")
def get_seller_product(
    product_id: str, user: User = Depends(require_active_seller), db: Session = Depends(get_db)
) -> dict:
    return serialize_product(owned_product(db, user.id, product_id))


@router.patch("/{product_id}")
def update_seller_product(
    product_id: str,
    payload: SellerProductInput,
    _csrf=Depends(require_csrf),
    user: User = Depends(require_active_seller),
    db: Session = Depends(get_db),
) -> dict:
    product = owned_product(db, user.id, product_id)
    if product.status not in {ProductLifecycle.DRAFT.value, ProductLifecycle.REJECTED.value}:
        raise HTTPException(409, {"code": "PRODUCT_LOCKED", "message": "Only draft or rejected products can be edited."})
    duplicate = db.scalar(select(Product.id).where(Product.slug == payload.slug, Product.id != product.id))
    if duplicate:
        raise HTTPException(409, {"code": "SLUG_IN_USE", "message": "Product slug already exists."})
    apply_input(product, payload, db, user.id)
    db.commit()
    return serialize_product(product)


@router.post("/{product_id}/duplicate", status_code=status.HTTP_201_CREATED)
def duplicate_seller_product(
    product_id: str,
    _csrf=Depends(require_csrf),
    user: User = Depends(require_active_seller),
    db: Session = Depends(get_db),
) -> dict:
    source = owned_product(db, user.id, product_id)
    product = Product(
        seller_id=user.id,
        category_id=source.category_id,
        slug=f"{source.slug}-copy-{uuid4().hex[:6]}",
        name=f"{source.name} copy",
        description=source.description,
        short_description=source.short_description,
        starting_price=source.starting_price,
        preview_kind=source.preview_kind,
        minimum_quantity=source.minimum_quantity,
        customizable=source.customizable,
        bulk_available=source.bulk_available,
        status=ProductLifecycle.DRAFT.value,
        active=False,
    )
    db.add(product)
    db.commit()
    return serialize_product(product)


@router.post("/{product_id}/submit")
def submit_seller_product(
    product_id: str,
    _csrf=Depends(require_csrf),
    user: User = Depends(require_active_seller),
    db: Session = Depends(get_db),
) -> dict:
    product = owned_product(db, user.id, product_id)
    if product.status not in {ProductLifecycle.DRAFT.value, ProductLifecycle.REJECTED.value}:
        raise HTTPException(409, {"code": "INVALID_LIFECYCLE", "message": "Product cannot be submitted."})
    product.status = ProductLifecycle.PENDING_REVIEW.value
    db.commit()
    return serialize_product(product)


@router.delete("/{product_id}")
def archive_seller_product(
    product_id: str,
    _csrf=Depends(require_csrf),
    user: User = Depends(require_active_seller),
    db: Session = Depends(get_db),
) -> dict:
    product = owned_product(db, user.id, product_id)
    product.status = ProductLifecycle.ARCHIVED.value
    product.active = False
    db.commit()
    return {"archived": True}


def moderation_product(db: Session, product_id: str) -> Product:
    product = db.scalar(select(Product).options(joinedload(Product.category)).where(Product.id == product_id))
    if product is None or product.seller_id is None:
        raise HTTPException(404, {"code": "PRODUCT_NOT_FOUND", "message": "Seller product not found."})
    return product


@moderation_router.post("/{product_id}/approve")
def approve_product(product_id: str, db: Session = Depends(get_db)) -> dict:
    product = moderation_product(db, product_id)
    if product.status != ProductLifecycle.PENDING_REVIEW.value:
        raise HTTPException(409, {"code": "INVALID_LIFECYCLE", "message": "Product is not pending review."})
    product.status = ProductLifecycle.PUBLISHED.value
    product.active = True
    db.add(AuditEvent(actor_type="ADMIN", actor_id=db.info.get("admin_actor_id", "api-key"), action="PRODUCT_PUBLISHED",
                      subject_type="PRODUCT", subject_id=product.id, details={}))
    db.commit()
    return serialize_product(product)


@moderation_router.post("/{product_id}/reject")
def reject_product(product_id: str, decision: ModerationDecision, db: Session = Depends(get_db)) -> dict:
    product = moderation_product(db, product_id)
    product.status = ProductLifecycle.REJECTED.value
    product.active = False
    db.add(AuditEvent(actor_type="ADMIN", actor_id=db.info.get("admin_actor_id", "api-key"), action="PRODUCT_REJECTED",
                      subject_type="PRODUCT", subject_id=product.id, details={"reason": decision.reason}))
    db.commit()
    return serialize_product(product)
