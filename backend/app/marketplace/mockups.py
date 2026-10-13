from decimal import Decimal

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.dependencies import require_active_seller, require_csrf
from app.core.database import get_db
from app.core.storage import media_url, save_upload
from app.marketplace.products import owned_product
from app.models import ProductImage, ProductMockup, ProductVariant, User

router = APIRouter(prefix="/seller/products/{product_id}", tags=["seller-variants-mockups"])


class VariantInput(BaseModel):
    sku: str = Field(min_length=1, max_length=100)
    colour: str = Field(default="", max_length=80)
    size: str = Field(default="", max_length=40)
    material: str = Field(default="", max_length=100)
    price_adjustment: Decimal = Field(default=0, ge=0)
    stock_quantity: int = Field(default=0, ge=0)
    active: bool = True


class MockupInput(BaseModel):
    variant_id: str | None = None
    view: str = Field(min_length=1, max_length=60)
    colour: str = Field(default="", max_length=80)
    image_url: str = Field(max_length=1000)
    sort_order: int = Field(default=0, ge=0)

    @field_validator("image_url")
    @classmethod
    def supported_image(cls, value: str) -> str:
        clean = value.split("?", 1)[0].lower()
        if not clean.endswith((".png", ".jpg", ".jpeg", ".webp")):
            raise ValueError("Mockups must be PNG, JPEG or WEBP images")
        if not value.startswith(("/images/products/", "/api/v1/media/products/")):
            raise ValueError("Use managed product media")
        return value


def variant_for_product(db: Session, product_id: str, variant_id: str) -> ProductVariant:
    variant = db.scalar(
        select(ProductVariant).where(ProductVariant.id == variant_id, ProductVariant.product_id == product_id)
    )
    if variant is None:
        raise HTTPException(404, {"code": "VARIANT_NOT_FOUND", "message": "Variant not found."})
    return variant


def mockup_for_product(db: Session, product_id: str, mockup_id: str) -> ProductMockup:
    mockup = db.scalar(
        select(ProductMockup).where(ProductMockup.id == mockup_id, ProductMockup.product_id == product_id)
    )
    if mockup is None:
        raise HTTPException(404, {"code": "MOCKUP_NOT_FOUND", "message": "Mockup not found."})
    return mockup


def validate_media_owner(image_url: str, seller_id: str) -> None:
    if image_url.startswith("/api/v1/media/products/") and not image_url.startswith(
        f"/api/v1/media/products/{seller_id}/"
    ):
        raise HTTPException(403, {"code": "MEDIA_NOT_OWNED", "message": "Mockup media belongs to another seller."})


def ensure_unique_mockup(db: Session, product_id: str, payload: MockupInput, exclude_id: str | None = None) -> None:
    statement = select(ProductMockup.id).where(
        ProductMockup.product_id == product_id,
        ProductMockup.variant_id == payload.variant_id,
        ProductMockup.view == payload.view,
        ProductMockup.colour == payload.colour,
    )
    if exclude_id:
        statement = statement.where(ProductMockup.id != exclude_id)
    if db.scalar(statement):
        raise HTTPException(409, {"code": "DUPLICATE_MOCKUP_VIEW", "message": "This mockup view already exists."})


def commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(409, {"code": "DUPLICATE_VARIANT_OR_VIEW", "message": "SKU or mockup view already exists."}) from error


@router.get("/variants")
def list_variants(product_id: str, user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> list[dict]:
    product = owned_product(db, user.id, product_id)
    return [{key: getattr(row, key) for key in ["id", "sku", "colour", "size", "material", "price_adjustment", "stock_quantity", "active"]} for row in product.variants]


@router.post("/variants", status_code=status.HTTP_201_CREATED)
def create_variant(product_id: str, payload: VariantInput, _csrf=Depends(require_csrf), user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    owned_product(db, user.id, product_id)
    variant = ProductVariant(product_id=product_id, **payload.model_dump())
    db.add(variant)
    commit(db)
    return {key: getattr(variant, key) for key in ["id", "sku", "colour", "size", "material", "price_adjustment", "stock_quantity", "active"]}


@router.patch("/variants/{variant_id}")
def update_variant(product_id: str, variant_id: str, payload: VariantInput, _csrf=Depends(require_csrf), user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    owned_product(db, user.id, product_id)
    variant = variant_for_product(db, product_id, variant_id)
    for key, value in payload.model_dump().items():
        setattr(variant, key, value)
    commit(db)
    return {key: getattr(variant, key) for key in ["id", "sku", "colour", "size", "material", "price_adjustment", "stock_quantity", "active"]}


@router.delete("/variants/{variant_id}")
def delete_variant(product_id: str, variant_id: str, _csrf=Depends(require_csrf), user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    owned_product(db, user.id, product_id)
    variant = variant_for_product(db, product_id, variant_id)
    variant.active = False
    db.commit()
    return {"archived": True}


@router.get("/mockups")
def list_mockups(product_id: str, user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> list[dict]:
    product = owned_product(db, user.id, product_id)
    return [{key: getattr(row, key) for key in ["id", "variant_id", "view", "colour", "image_url", "sort_order"]} for row in product.mockups]


@router.post("/mockups", status_code=status.HTTP_201_CREATED)
def create_mockup(product_id: str, payload: MockupInput, _csrf=Depends(require_csrf), user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    owned_product(db, user.id, product_id)
    if payload.variant_id:
        variant_for_product(db, product_id, payload.variant_id)
    validate_media_owner(payload.image_url, user.id)
    ensure_unique_mockup(db, product_id, payload)
    mockup = ProductMockup(product_id=product_id, **payload.model_dump())
    db.add(mockup)
    commit(db)
    return {key: getattr(mockup, key) for key in ["id", "variant_id", "view", "colour", "image_url", "sort_order"]}


@router.patch("/mockups/{mockup_id}")
def update_mockup(product_id: str, mockup_id: str, payload: MockupInput, _csrf=Depends(require_csrf), user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    owned_product(db, user.id, product_id)
    mockup = mockup_for_product(db, product_id, mockup_id)
    if payload.variant_id:
        variant_for_product(db, product_id, payload.variant_id)
    validate_media_owner(payload.image_url, user.id)
    ensure_unique_mockup(db, product_id, payload, mockup.id)
    for key, value in payload.model_dump().items():
        setattr(mockup, key, value)
    commit(db)
    return {key: getattr(mockup, key) for key in ["id", "variant_id", "view", "colour", "image_url", "sort_order"]}


@router.delete("/mockups/{mockup_id}")
def delete_mockup(product_id: str, mockup_id: str, _csrf=Depends(require_csrf), user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    owned_product(db, user.id, product_id)
    db.delete(mockup_for_product(db, product_id, mockup_id))
    db.commit()
    return {"deleted": True}


@router.post("/images", status_code=status.HTTP_201_CREATED)
async def upload_product_image(product_id: str, alt: str = "", view: str = "Front",
                               file: UploadFile = File(...), _csrf=Depends(require_csrf),
                               user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    product = owned_product(db, user.id, product_id)
    if file.content_type not in {"image/png", "image/jpeg"}:
        raise HTTPException(415, {"code": "IMAGE_TYPE_INVALID", "message": "Product images must be PNG or JPEG."})
    storage_key, size = await save_upload(file, f"products/{user.id}/{product.id}", public=True)
    image = ProductImage(product_id=product.id, storage_key=storage_key, url=media_url(storage_key),
                         alt=alt[:300] or product.name, role=view[:60], sort_order=len(product.images),
                         is_primary=not product.images)
    db.add(image); commit(db)
    return {"id": image.id, "url": image.url, "alt": image.alt, "role": image.role, "size": size}


@router.delete("/images/{image_id}")
def delete_product_image(product_id: str, image_id: str, _csrf=Depends(require_csrf),
                         user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    owned_product(db, user.id, product_id)
    image = db.scalar(select(ProductImage).where(ProductImage.id == image_id, ProductImage.product_id == product_id))
    if image is None:
        raise HTTPException(404, {"code": "IMAGE_NOT_FOUND", "message": "Product image not found."})
    db.delete(image); db.commit()
    return {"deleted": True}
