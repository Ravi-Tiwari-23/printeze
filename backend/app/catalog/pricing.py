from decimal import Decimal

from fastapi import HTTPException
from pydantic import ValidationError

from app.marketplace.pricing import (
    PricingInput,
    PricingPromotion,
    PricingTier,
    calculate_line_price,
)


def calculate_price(product, quantity, variant_id=None, customization=None):
    custom = customization or {}
    if not isinstance(quantity, int) or quantity < product.minimum_quantity or quantity > 1_000_000:
        raise HTTPException(422, detail="Quantity does not meet this product's minimum order.")
    if quantity == 1 and not product.allow_single_order:
        raise HTTPException(422, detail="This product is only available for bulk orders.")
    if quantity > 9 and not product.bulk_available:
        raise HTTPException(422, detail="Bulk ordering is unavailable for this product.")
    variant = next((item for item in product.variants if item.id == variant_id and item.active), None)
    if variant_id and variant is None:
        raise HTTPException(422, detail="Variant does not belong to this product.")
    if product.variants and variant is None:
        raise HTTPException(422, detail="Select an available product variant.")
    if product.track_inventory and (variant is None or variant.stock_quantity < quantity):
        raise HTTPException(409, detail="Insufficient variant inventory.")
    mode = custom.get("customization_mode")
    config = product.customization_config or {}
    if mode and (not product.customizable or mode not in config.get("modes", ["TEXT"])):
        raise HTTPException(422, detail="Unsupported customisation mode.")
    if len(custom.get("text", "")) > config.get("max_text_length", 60):
        raise HTTPException(422, detail="Custom text exceeds the product's limit.")
    placement = custom.get("placement")
    areas = [area.name for area in product.print_areas if area.active] or config.get("positions", [])
    if placement and placement not in areas:
        raise HTTPException(422, detail="Invalid print area.")
    font = custom.get("font")
    if font and font not in config.get("fonts", ["Modern", "Classic", "Handwritten", "Bold"]):
        raise HTTPException(422, detail="Unsupported font.")
    charge = Decimal(str(config.get("charges", {}).get(mode, 0)))
    design_charge = Decimal(str(config.get("design_service_fee", 0))) if mode == "DESIGN_SERVICE" else Decimal(0)
    tiers = [PricingTier(min_quantity=item.min_quantity, max_quantity=item.max_quantity,
                         unit_price=item.unit_price, label=item.label) for item in product.bulk_tiers]
    if not tiers:
        tiers = [PricingTier.model_validate(item) for item in product.price_tiers]
    promotions = [PricingPromotion(id=item.id, name=item.name, discount_type=item.discount_type,
                                    value=item.value, min_quantity=item.min_quantity, starts_at=item.starts_at,
                                    ends_at=item.ends_at, active=item.active, stackable=item.stackable,
                                    priority=item.priority) for item in getattr(product, "promotions", [])]
    try:
        result = calculate_line_price(PricingInput(
            base_unit_price=product.starting_price, quantity=quantity, tiers=tiers,
            variant_adjustment=variant.price_adjustment if variant else 0,
            customization_charge=charge, print_area_charge=Decimal(str(custom.get("print_area_charge", 0))),
            design_service_charge=design_charge, promotions=promotions,
        ))
    except (ValidationError, ValueError) as error:
        raise HTTPException(422, detail=str(error)) from error
    requires_quote = product.bulk_available and quantity >= product.quote_threshold
    regular_total = (product.starting_price + (variant.price_adjustment if variant else 0) + charge) * quantity + design_charge
    unit_price = result.unit_price.quantize(Decimal(1)) if result.unit_price == result.unit_price.to_integral() else result.unit_price
    total = result.total.quantize(Decimal(1)) if result.total == result.total.to_integral() else result.total
    return {"product_slug": product.slug, "quantity": quantity, "base_unit_price": result.base_unit_price,
            "customization_charge": result.per_unit_charges, "unit_price": None if requires_quote else unit_price,
            "total": None if requires_quote else total, "regular_total": regular_total,
            "savings": max(Decimal(0), regular_total - result.total), "requires_quote": requires_quote,
            "tier_label": f"{product.quote_threshold}+" if requires_quote else result.tier_label}
