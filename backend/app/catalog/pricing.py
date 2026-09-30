from decimal import Decimal

from fastapi import HTTPException


def calculate_price(product, quantity, variant_id=None, customization=None):
    custom = customization or {}
    if not isinstance(quantity, int) or quantity < product.minimum_quantity or quantity > 1_000_000:
        raise HTTPException(422, detail="Quantity does not meet this product's minimum order.")
    if quantity == 1 and not product.allow_single_order:
        raise HTTPException(422, detail="This product is only available for bulk orders.")
    if quantity > 1 and not product.bulk_available and quantity > 9:
        raise HTTPException(422, detail="Bulk ordering is unavailable for this product.")
    variant = next((v for v in product.variants if v.id == variant_id and v.active), None)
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
    areas = [a.name for a in product.print_areas if a.active] or config.get("positions", [])
    if placement and placement not in areas:
        raise HTTPException(422, detail="Invalid print area.")
    font = custom.get("font")
    if font and font not in config.get("fonts", ["Modern", "Classic", "Handwritten", "Bold"]):
        raise HTTPException(422, detail="Unsupported font.")
    base = product.starting_price + (variant.price_adjustment if variant else Decimal(0))
    charge = Decimal(str(config.get("design_service_fee", 0))) if mode == "DESIGN_SERVICE" else Decimal(str(config.get("charges", {}).get(mode, 0)))
    tier = None
    tiers = [{"min_quantity": t.min_quantity, "max_quantity": t.max_quantity, "unit_price": t.unit_price, "label": t.label} for t in product.bulk_tiers] or product.price_tiers
    if product.bulk_available:
        for item in tiers:
            if item["min_quantity"] <= quantity and (item.get("max_quantity") is None or quantity <= item["max_quantity"]): tier = item
    unit = (Decimal(str(tier["unit_price"])) + (variant.price_adjustment if variant else 0) if tier else base) + charge
    requires_quote = product.bulk_available and quantity >= product.quote_threshold
    return {"product_slug": product.slug, "quantity": quantity, "base_unit_price": base, "customization_charge": charge,
            "unit_price": None if requires_quote else unit, "total": None if requires_quote else unit*quantity,
            "regular_total": (base+charge)*quantity, "savings": max(Decimal(0), (base+charge-unit)*quantity),
            "requires_quote": requires_quote, "tier_label": f"{product.quote_threshold}+" if requires_quote else (tier.get("label") or f"{tier['min_quantity']}+ units") if tier else "Standard price"}
