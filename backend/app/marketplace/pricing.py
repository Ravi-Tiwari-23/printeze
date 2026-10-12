from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from itertools import pairwise

from pydantic import BaseModel, Field, model_validator

MONEY = Decimal("0.01")


class PricingTier(BaseModel):
    min_quantity: int = Field(ge=1)
    max_quantity: int | None = Field(default=None, ge=1)
    unit_price: Decimal = Field(ge=0)
    label: str = ""

    @model_validator(mode="after")
    def valid_range(self):
        if self.max_quantity is not None and self.max_quantity < self.min_quantity:
            raise ValueError("Tier maximum cannot be below its minimum")
        return self


class PricingPromotion(BaseModel):
    id: str = ""
    name: str
    discount_type: str = Field(pattern="^(PERCENTAGE|FIXED)$")
    value: Decimal = Field(gt=0)
    min_quantity: int = Field(default=1, ge=1)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    active: bool = True
    stackable: bool = False
    priority: int = 0


class PricingInput(BaseModel):
    base_unit_price: Decimal = Field(ge=0)
    quantity: int = Field(ge=1, le=1_000_000)
    tiers: list[PricingTier] = Field(default_factory=list)
    variant_adjustment: Decimal = Decimal(0)
    customization_charge: Decimal = Field(default=Decimal(0), ge=0)
    print_area_charge: Decimal = Field(default=Decimal(0), ge=0)
    design_service_charge: Decimal = Field(default=Decimal(0), ge=0)
    promotions: list[PricingPromotion] = Field(default_factory=list)
    at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @model_validator(mode="after")
    def unambiguous_tiers(self):
        tiers = sorted(self.tiers, key=lambda tier: tier.min_quantity)
        for left, right in pairwise(tiers):
            if left.max_quantity is None or left.max_quantity >= right.min_quantity:
                raise ValueError("Pricing tiers overlap")
        return self


class PricingBreakdown(BaseModel):
    quantity: int
    tier_label: str
    base_unit_price: Decimal
    adjusted_unit_price: Decimal
    per_unit_charges: Decimal
    merchandise_subtotal: Decimal
    design_service_charge: Decimal
    discount: Decimal
    applied_promotions: list[str]
    total: Decimal
    unit_price: Decimal


def money(value: Decimal) -> Decimal:
    return value.quantize(MONEY, rounding=ROUND_HALF_UP)


def promotion_discount(promotion: PricingPromotion, subtotal: Decimal) -> Decimal:
    return subtotal * promotion.value / 100 if promotion.discount_type == "PERCENTAGE" else promotion.value


def calculate_line_price(payload: PricingInput) -> PricingBreakdown:
    matches = [tier for tier in payload.tiers if tier.min_quantity <= payload.quantity and (tier.max_quantity is None or payload.quantity <= tier.max_quantity)]
    tier = matches[0] if matches else None
    adjusted = max(Decimal(0), (tier.unit_price if tier else payload.base_unit_price) + payload.variant_adjustment)
    charges = payload.customization_charge + payload.print_area_charge
    merchandise = (adjusted + charges) * payload.quantity
    before_discount = merchandise + payload.design_service_charge
    at = payload.at if payload.at.tzinfo else payload.at.replace(tzinfo=UTC)
    eligible = [promo for promo in payload.promotions if promo.active and promo.min_quantity <= payload.quantity
                and (promo.starts_at is None or promo.starts_at.replace(tzinfo=promo.starts_at.tzinfo or UTC) <= at)
                and (promo.ends_at is None or promo.ends_at.replace(tzinfo=promo.ends_at.tzinfo or UTC) >= at)]
    stackable = sorted((promo for promo in eligible if promo.stackable), key=lambda promo: promo.priority, reverse=True)
    regular = [promo for promo in eligible if not promo.stackable]
    best = max(regular, key=lambda promo: promotion_discount(promo, before_discount), default=None)
    applied = stackable + ([best] if best else [])
    discount = min(before_discount, sum((promotion_discount(promo, before_discount) for promo in applied), Decimal(0)))
    total = max(Decimal(0), before_discount - discount)
    tier_label = (tier.label or f"{tier.min_quantity}+ units") if tier else "Standard price"
    return PricingBreakdown(quantity=payload.quantity, tier_label=tier_label,
                            base_unit_price=money(payload.base_unit_price), adjusted_unit_price=money(adjusted), per_unit_charges=money(charges),
                            merchandise_subtotal=money(merchandise), design_service_charge=money(payload.design_service_charge),
                            discount=money(discount), applied_promotions=[promo.name for promo in applied],
                            total=money(total), unit_price=money(total / payload.quantity))
