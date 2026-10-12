from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.marketplace.pricing import (
    PricingInput,
    PricingPromotion,
    PricingTier,
    calculate_line_price,
)


def test_prd_599_quantity_two_twenty_percent_off() -> None:
    result = calculate_line_price(PricingInput(
        base_unit_price=Decimal(599), quantity=2,
        promotions=[PricingPromotion(name="Launch", discount_type="PERCENTAGE", value=20)],
    ))
    assert result.merchandise_subtotal == Decimal("1198.00")
    assert result.discount == Decimal("239.60")
    assert result.total == Decimal("958.40")
    assert result.unit_price == Decimal("479.20")


@pytest.mark.parametrize(("quantity", "expected"), [(1, "599.00"), (9, "599.00"), (10, "500.00"), (24, "500.00"), (25, "450.00"), (100, "450.00")])
def test_tier_boundaries_and_gaps(quantity: int, expected: str) -> None:
    result = calculate_line_price(PricingInput(base_unit_price=599, quantity=quantity, tiers=[
        PricingTier(min_quantity=10, max_quantity=24, unit_price=500),
        PricingTier(min_quantity=25, max_quantity=None, unit_price=450),
    ]))
    assert result.adjusted_unit_price == Decimal(expected)


def test_overlaps_are_rejected() -> None:
    with pytest.raises(ValidationError):
        PricingInput(base_unit_price=599, quantity=10, tiers=[
            PricingTier(min_quantity=2, max_quantity=10, unit_price=550),
            PricingTier(min_quantity=10, max_quantity=20, unit_price=500),
        ])


def test_variant_charges_expiry_stacking_best_offer_and_non_negative_total() -> None:
    now = datetime.now(UTC)
    result = calculate_line_price(PricingInput(
        base_unit_price=500, quantity=2, variant_adjustment=50, customization_charge=20,
        print_area_charge=10, design_service_charge=100, at=now,
        promotions=[
            PricingPromotion(name="Expired", discount_type="PERCENTAGE", value=99, ends_at=now - timedelta(days=1)),
            PricingPromotion(name="Small", discount_type="FIXED", value=100),
            PricingPromotion(name="Best", discount_type="PERCENTAGE", value=20),
            PricingPromotion(name="Member", discount_type="FIXED", value=50, stackable=True),
            PricingPromotion(name="Inactive", discount_type="FIXED", value=9999, active=False),
        ],
    ))
    assert result.merchandise_subtotal == Decimal("1160.00")
    assert result.design_service_charge == Decimal("100.00")
    assert result.applied_promotions == ["Member", "Best"]
    assert result.discount == Decimal("302.00")
    assert result.total == Decimal("958.00")
    free = calculate_line_price(PricingInput(base_unit_price=10, quantity=1,
        promotions=[PricingPromotion(name="Huge", discount_type="FIXED", value=1000)]))
    assert free.total == Decimal("0.00")
