from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import require_active_seller, require_csrf
from app.core.database import get_db
from app.marketplace.pricing import PricingInput, PricingTier
from app.marketplace.products import owned_product
from app.models import BulkPriceTier, Promotion, User

router = APIRouter(prefix="/seller/products/{product_id}/pricing", tags=["seller-pricing"])
PREVIEW_QUANTITIES = [1, 2, 5, 10, 25, 50, 100]


class TierSet(BaseModel):
    tiers: list[PricingTier]

    @model_validator(mode="after")
    def no_overlaps(self):
        PricingInput(base_unit_price=0, quantity=1, tiers=self.tiers)
        return self


class PromotionInput(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    code: str | None = Field(default=None, max_length=60)
    discount_type: str = Field(pattern="^(PERCENTAGE|FIXED)$")
    value: Decimal = Field(gt=0)
    min_quantity: int = Field(default=1, ge=1)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    stackable: bool = False
    active: bool = True
    priority: int = 0

    @model_validator(mode="after")
    def valid_promotion(self):
        if self.discount_type == "PERCENTAGE" and self.value > 100:
            raise ValueError("Percentage discount cannot exceed 100")
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValueError("Promotion end must follow its start")
        return self


def serialize_promotion(item: Promotion) -> dict:
    return {key: getattr(item, key) for key in ["id", "name", "code", "discount_type", "value", "min_quantity", "starts_at", "ends_at", "stackable", "active", "priority"]}


@router.get("")
def get_pricing(product_id: str, user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    product = owned_product(db, user.id, product_id)
    return {"tiers": [{"id": tier.id, "min_quantity": tier.min_quantity, "max_quantity": tier.max_quantity,
                       "unit_price": tier.unit_price, "label": tier.label} for tier in product.bulk_tiers],
            "promotions": [serialize_promotion(item) for item in product.promotions],
            "preview_quantities": PREVIEW_QUANTITIES}


@router.put("/tiers")
def replace_tiers(product_id: str, payload: TierSet, _csrf=Depends(require_csrf), user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    product = owned_product(db, user.id, product_id)
    product.bulk_tiers.clear()
    db.flush()
    product.bulk_tiers = [BulkPriceTier(**tier.model_dump()) for tier in payload.tiers]
    db.commit()
    return {"tiers": [{"id": tier.id, "min_quantity": tier.min_quantity, "max_quantity": tier.max_quantity,
                       "unit_price": tier.unit_price, "label": tier.label} for tier in product.bulk_tiers]}


@router.post("/promotions", status_code=status.HTTP_201_CREATED)
def create_promotion(product_id: str, payload: PromotionInput, _csrf=Depends(require_csrf), user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    owned_product(db, user.id, product_id)
    promotion = Promotion(seller_id=user.id, product_id=product_id, **payload.model_dump())
    db.add(promotion)
    db.commit()
    return serialize_promotion(promotion)


@router.patch("/promotions/{promotion_id}")
def update_promotion(product_id: str, promotion_id: str, payload: PromotionInput, _csrf=Depends(require_csrf), user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    owned_product(db, user.id, product_id)
    promotion = db.scalar(select(Promotion).where(Promotion.id == promotion_id, Promotion.product_id == product_id, Promotion.seller_id == user.id))
    if promotion is None:
        raise HTTPException(404, {"code": "PROMOTION_NOT_FOUND", "message": "Promotion not found."})
    for key, value in payload.model_dump().items():
        setattr(promotion, key, value)
    db.commit()
    return serialize_promotion(promotion)


@router.delete("/promotions/{promotion_id}")
def delete_promotion(product_id: str, promotion_id: str, _csrf=Depends(require_csrf), user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    owned_product(db, user.id, product_id)
    promotion = db.scalar(select(Promotion).where(Promotion.id == promotion_id, Promotion.product_id == product_id, Promotion.seller_id == user.id))
    if promotion is None:
        raise HTTPException(404, {"code": "PROMOTION_NOT_FOUND", "message": "Promotion not found."})
    db.delete(promotion)
    db.commit()
    return {"deleted": True}
