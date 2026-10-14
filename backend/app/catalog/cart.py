import hashlib
import secrets
from decimal import Decimal

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import optional_current_user, require_csrf, require_verified_customer
from app.catalog.demo import is_demo_product
from app.catalog.pricing import calculate_price
from app.core.database import get_db
from app.fulfillment.payments import payment_provider, serialize_intent
from app.models import Cart, CartItem, DesignRequest, Order, OrderItem, Product, SavedDesign, User

router = APIRouter(tags=["cart and orders"])


class CartInput(BaseModel):
    product_id: str
    variant_id: str | None = None
    quantity: int = Field(ge=1, le=1_000_000)
    customization: dict = Field(default_factory=dict)
    saved_design_id: str | None = None


class Customer(BaseModel):
    name: str = Field(min_length=2, max_length=140)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=30)
    address: str = Field(min_length=10, max_length=500)
    city: str = Field(min_length=2, max_length=100)
    postcode: str = Field(pattern=r"^\d{6}$")


def get_cart(db, token):
    cart = db.scalar(select(Cart).where(Cart.token_hash == hashlib.sha256(token.encode()).hexdigest()))
    if not cart: raise HTTPException(401, detail="A valid cart token is required.")
    return cart


def read_cart(cart, db):
    items = []
    for item in cart.items:
        product = db.get(Product, item.product_id)
        if product is None:
            raise HTTPException(404, detail="Product unavailable.")
        if is_demo_product(product):
            items.append({"id": item.id, "product_id": product.id, "variant_id": item.variant_id,
                          "saved_design_id": item.saved_design_id, "slug": product.slug, "name": product.name,
                          "quantity": item.quantity, "unit_price": 0, "customization": item.customization,
                          "media": product.media if not product.images else [{"url": product.images[0].url,
                          "alt": product.images[0].alt, "crop": product.images[0].crop}],
                          "tier_label": "Demo preview", "is_demo": True})
            continue
        price = calculate_price(product, item.quantity, item.variant_id, item.customization)
        if price["requires_quote"]: raise HTTPException(409, detail="Request a quote for this quantity.")
        item.unit_price = price["unit_price"]
        items.append({"id": item.id, "product_id": product.id, "variant_id": item.variant_id, "saved_design_id": item.saved_design_id, "slug": product.slug, "name": product.name, "quantity": item.quantity, "unit_price": item.unit_price, "customization": item.customization, "media": product.media if not product.images else [{"url": product.images[0].url, "alt": product.images[0].alt, "crop": product.images[0].crop}], "tier_label": price["tier_label"]})
    return {"id": cart.id, "items": items, "total": sum(i["unit_price"]*i["quantity"] for i in items)}


@router.post("/carts", status_code=201)
def create_cart(db: Session = Depends(get_db)):
    token = secrets.token_urlsafe(32)
    cart = Cart(token_hash=hashlib.sha256(token.encode()).hexdigest())
    db.add(cart); db.commit()
    return {"id": cart.id, "token": token}


@router.get("/cart")
def get_current_cart(x_cart_token: str = Header(default=""), db: Session = Depends(get_db)):
    cart = get_cart(db, x_cart_token)
    result = read_cart(cart, db); db.commit()
    return result


@router.post("/cart/claim")
def claim_cart(x_cart_token: str = Header(default=""), _csrf=Depends(require_csrf),
               user: User = Depends(require_verified_customer), db: Session = Depends(get_db)):
    cart = get_cart(db, x_cart_token)
    if cart.customer_id and cart.customer_id != user.id:
        raise HTTPException(409, detail="This cart belongs to another customer.")
    cart.customer_id = user.id
    db.commit()
    return read_cart(cart, db)


def validate_item(payload, db, user=None):
    product = db.get(Product, payload.product_id)
    if not product or not product.active or product.status not in {"active", "PUBLISHED"}: raise HTTPException(404, detail="Product unavailable.")
    if is_demo_product(product): raise HTTPException(409, detail="Demo products are previews and cannot be purchased.")
    price = calculate_price(product, payload.quantity, payload.variant_id, payload.customization)
    if price["requires_quote"]: raise HTTPException(409, detail="Request a quote for this quantity.")
    custom = payload.customization
    artwork = custom.get("artwork_file_key")
    if custom.get("customization_mode") in ["PHOTO", "LOGO", "ARTWORK_UPLOAD"]:
        from app.core.storage import upload_exists
        if not artwork or not artwork.startswith("customer-artwork/") or not upload_exists(artwork):
            raise HTTPException(422, detail="Upload a valid artwork file before adding this item.")
    request = None
    if custom.get("customization_mode") == "DESIGN_SERVICE":
        request = db.scalar(select(DesignRequest).where(DesignRequest.reference == custom.get("design_request_reference"), DesignRequest.product_id == product.id))
        if not request: raise HTTPException(422, detail="Save your design request first.")
    design = None
    if payload.saved_design_id:
        if user is None or user.role != "CUSTOMER":
            raise HTTPException(401, detail="Sign in to use a saved design.")
        design = db.scalar(select(SavedDesign).where(SavedDesign.id == payload.saved_design_id,
                                                     SavedDesign.customer_id == user.id,
                                                     SavedDesign.product_id == product.id))
        if design is None:
            raise HTTPException(422, detail="Saved design is unavailable for this product.")
    return price, request, design


@router.post("/cart/items", status_code=201)
def add_item(payload: CartInput, x_cart_token: str = Header(default=""),
             user: User | None = Depends(optional_current_user), db: Session = Depends(get_db)):
    cart = get_cart(db, x_cart_token)
    price, request, design = validate_item(payload, db, user)
    item = CartItem(cart_id=cart.id, product_id=payload.product_id, variant_id=payload.variant_id, quantity=payload.quantity, customization=payload.customization, unit_price=price["unit_price"], design_request_id=request.id if request else None,
                    saved_design_id=design.id if design else None, pricing_snapshot=jsonable_encoder(price))
    db.add(item); db.flush()
    if request: request.cart_item_id = item.id
    db.commit()
    return {"id": item.id, **price}


@router.patch("/cart/items/{item_id}")
def update_item(item_id: str, payload: CartInput, x_cart_token: str = Header(default=""),
                user: User | None = Depends(optional_current_user), db: Session = Depends(get_db)):
    cart = get_cart(db, x_cart_token)
    item = next((i for i in cart.items if i.id == item_id), None)
    if not item: raise HTTPException(404, detail="Cart item unavailable.")
    price, request, design = validate_item(payload, db, user)
    item.product_id, item.variant_id, item.quantity, item.customization = payload.product_id, payload.variant_id, payload.quantity, payload.customization
    item.unit_price, item.design_request_id = price["unit_price"], request.id if request else None
    item.saved_design_id, item.pricing_snapshot = design.id if design else None, jsonable_encoder(price)
    db.commit()
    return price


@router.delete("/cart/items/{item_id}", status_code=204)
def remove_item(item_id: str, x_cart_token: str = Header(default=""), db: Session = Depends(get_db)):
    cart = get_cart(db, x_cart_token)
    item = next((i for i in cart.items if i.id == item_id), None)
    if not item: raise HTTPException(404, detail="Cart item unavailable.")
    db.delete(item); db.commit()


@router.post("/orders", status_code=201)
def create_order(payload: Customer, x_cart_token: str = Header(default=""), _csrf=Depends(require_csrf),
                 user: User = Depends(require_verified_customer), db: Session = Depends(get_db)):
    cart = get_cart(db, x_cart_token)
    if cart.customer_id != user.id:
        raise HTTPException(409, detail="Claim this cart before checkout.")
    if str(payload.email).lower() != user.email.lower():
        raise HTTPException(422, detail="Checkout email must match your verified account.")
    for item in cart.items:
        product = db.get(Product, item.product_id)
        if product is None or is_demo_product(product):
            raise HTTPException(409, detail="Remove unavailable or demo previews from your cart before checkout.")
    # Retrying checkout returns the same pending order; no duplicate charge or order.
    existing = db.scalar(select(Order).where(Order.cart_id == cart.id, Order.status == "awaiting_payment"))
    if existing: return {"id": existing.id, "status": existing.status, "total": existing.total,
                         "payment_intent": {"id": existing.payment_intent_id, "provider": existing.payment_provider,
                                            "status": existing.payment_status, "development_only": existing.payment_provider == "development"}}
    if not cart.items: raise HTTPException(422, detail="Your cart is empty.")
    summary = read_cart(cart, db)
    order = Order(cart_id=cart.id, customer_id=user.id, customer=payload.model_dump(mode="json"), total=Decimal(summary["total"]))
    db.add(order); db.flush()
    for item in cart.items:
        product = db.get(Product, item.product_id)
        price = calculate_price(product, item.quantity, item.variant_id, item.customization)
        snapshot = {"name": product.name, "slug": product.slug, "sku": product.sku, "seller_id": product.seller_id,
                    "variant_id": item.variant_id, "customization": item.customization,
                    "saved_design_version": db.get(SavedDesign, item.saved_design_id).version if item.saved_design_id else None}
        line = OrderItem(order_id=order.id, product_id=product.id, seller_id=product.seller_id,
                         saved_design_id=item.saved_design_id, quantity=item.quantity, unit_price=price["unit_price"],
                         snapshot=snapshot, pricing_snapshot=jsonable_encoder(price))
        db.add(line); db.flush()
        if item.design_request_id: db.get(DesignRequest, item.design_request_id).order_item_id = line.id
    intent = payment_provider().create_checkout(order)
    order.payment_provider, order.payment_intent_id, order.payment_status = intent.provider, intent.id, intent.status
    db.commit()
    return {"id": order.id, "status": order.status, "total": order.total,
            "payment_intent": serialize_intent(intent)}
