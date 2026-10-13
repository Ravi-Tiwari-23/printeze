from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.auth.customer import user_read
from app.auth.dependencies import require_csrf, require_customer
from app.catalog.cart import CartInput, get_cart, validate_item
from app.catalog.router import serialize_product
from app.core.database import get_db
from app.models import CartItem, CustomerAddress, Product, User, WishlistItem

router = APIRouter(prefix="/account", tags=["customer-account"])


class ProfileUpdate(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    mobile: str | None = Field(default=None, max_length=30)


class AddressInput(BaseModel):
    label: str = Field(min_length=1, max_length=60)
    recipient_name: str = Field(min_length=2, max_length=160)
    phone: str = Field(min_length=7, max_length=30)
    line1: str = Field(min_length=5, max_length=240)
    line2: str = Field(default="", max_length=240)
    city: str = Field(min_length=2, max_length=100)
    state: str = Field(min_length=2, max_length=100)
    postcode: str = Field(pattern=r"^\d{6}$")
    is_default: bool = False


class WishlistMerge(BaseModel):
    product_ids: list[str] = Field(default_factory=list, max_length=500)


class WishlistMove(BaseModel):
    quantity: int = Field(default=1, ge=1, le=1_000_000)
    variant_id: str | None = None
    customization: dict = Field(default_factory=dict)


def serialize_address(address: CustomerAddress) -> dict:
    return {key: getattr(address, key) for key in (
        "id", "label", "recipient_name", "phone", "line1", "line2", "city", "state", "postcode", "is_default"
    )}


def owned_address(db: Session, customer_id: str, address_id: str) -> CustomerAddress:
    address = db.scalar(select(CustomerAddress).where(
        CustomerAddress.id == address_id, CustomerAddress.customer_id == customer_id
    ))
    if address is None:
        raise HTTPException(404, {"code": "ADDRESS_NOT_FOUND", "message": "Address not found."})
    return address


def clear_default(db: Session, customer_id: str) -> None:
    db.execute(update(CustomerAddress).where(CustomerAddress.customer_id == customer_id).values(is_default=False))


@router.get("/profile")
def read_profile(user: User = Depends(require_customer)) -> dict:
    return user_read(user).model_dump(mode="json")


@router.patch("/profile")
def update_profile(payload: ProfileUpdate, _csrf=Depends(require_csrf), user: User = Depends(require_customer), db: Session = Depends(get_db)) -> dict:
    user.customer_profile.full_name = payload.full_name.strip()
    user.customer_profile.mobile = payload.mobile.strip() if payload.mobile else None
    db.commit()
    return user_read(user).model_dump(mode="json")


@router.get("/addresses")
def list_addresses(user: User = Depends(require_customer), db: Session = Depends(get_db)) -> dict:
    items = db.scalars(select(CustomerAddress).where(CustomerAddress.customer_id == user.id).order_by(
        CustomerAddress.is_default.desc(), CustomerAddress.created_at
    ))
    return {"items": [serialize_address(item) for item in items]}


@router.post("/addresses", status_code=status.HTTP_201_CREATED)
def create_address(payload: AddressInput, _csrf=Depends(require_csrf), user: User = Depends(require_customer), db: Session = Depends(get_db)) -> dict:
    existing = db.scalar(select(CustomerAddress.id).where(CustomerAddress.customer_id == user.id).limit(1))
    default = payload.is_default or existing is None
    if default:
        clear_default(db, user.id)
    address = CustomerAddress(customer_id=user.id, **payload.model_dump(exclude={"is_default"}), is_default=default)
    db.add(address)
    db.commit()
    return serialize_address(address)


@router.patch("/addresses/{address_id}")
def update_address(address_id: str, payload: AddressInput, _csrf=Depends(require_csrf), user: User = Depends(require_customer), db: Session = Depends(get_db)) -> dict:
    address = owned_address(db, user.id, address_id)
    if payload.is_default:
        clear_default(db, user.id)
    for key, value in payload.model_dump().items():
        setattr(address, key, value)
    db.commit()
    return serialize_address(address)


@router.delete("/addresses/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_address(address_id: str, _csrf=Depends(require_csrf), user: User = Depends(require_customer), db: Session = Depends(get_db)) -> None:
    address = owned_address(db, user.id, address_id)
    was_default = address.is_default
    db.delete(address)
    db.flush()
    if was_default:
        replacement = db.scalar(select(CustomerAddress).where(CustomerAddress.customer_id == user.id).order_by(CustomerAddress.created_at).limit(1))
        if replacement:
            replacement.is_default = True
    db.commit()


def public_product(db: Session, product_id: str) -> Product:
    product = db.get(Product, product_id)
    if product is None or not product.active or product.status not in {"active", "PUBLISHED"}:
        raise HTTPException(404, {"code": "PRODUCT_NOT_FOUND", "message": "Product unavailable."})
    return product


def wishlist_read(db: Session, customer_id: str) -> dict:
    rows = list(db.scalars(select(WishlistItem).where(
        WishlistItem.customer_id == customer_id
    ).order_by(WishlistItem.created_at.desc())))
    products = {product.id: product for product in db.scalars(select(Product).where(
        Product.id.in_([row.product_id for row in rows])
    )).unique()} if rows else {}
    items = [{"id": row.id, "created_at": row.created_at, "product": serialize_product(products[row.product_id])}
             for row in rows if row.product_id in products and products[row.product_id].active]
    return {"items": items, "count": len(items)}


@router.get("/wishlist")
def list_wishlist(user: User = Depends(require_customer), db: Session = Depends(get_db)) -> dict:
    return wishlist_read(db, user.id)


@router.post("/wishlist/items/{product_id}", status_code=status.HTTP_201_CREATED)
def add_wishlist_item(product_id: str, _csrf=Depends(require_csrf), user: User = Depends(require_customer), db: Session = Depends(get_db)) -> dict:
    public_product(db, product_id)
    item = db.scalar(select(WishlistItem).where(
        WishlistItem.customer_id == user.id, WishlistItem.product_id == product_id
    ))
    if item is None:
        db.add(WishlistItem(customer_id=user.id, product_id=product_id))
        db.commit()
    return wishlist_read(db, user.id)


@router.delete("/wishlist/items/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_wishlist_item(product_id: str, _csrf=Depends(require_csrf), user: User = Depends(require_customer), db: Session = Depends(get_db)) -> None:
    item = db.scalar(select(WishlistItem).where(
        WishlistItem.customer_id == user.id, WishlistItem.product_id == product_id
    ))
    if item is None:
        raise HTTPException(404, {"code": "WISHLIST_ITEM_NOT_FOUND", "message": "Wishlist item not found."})
    db.delete(item)
    db.commit()


@router.post("/wishlist/merge")
def merge_wishlist(payload: WishlistMerge, _csrf=Depends(require_csrf), user: User = Depends(require_customer), db: Session = Depends(get_db)) -> dict:
    unique_ids = list(dict.fromkeys(payload.product_ids))
    valid_ids = set(db.scalars(select(Product.id).where(
        Product.id.in_(unique_ids), Product.active.is_(True), Product.status.in_(["active", "PUBLISHED"])
    ))) if unique_ids else set()
    existing = set(db.scalars(select(WishlistItem.product_id).where(WishlistItem.customer_id == user.id)))
    db.add_all(WishlistItem(customer_id=user.id, product_id=product_id) for product_id in valid_ids - existing)
    db.commit()
    return wishlist_read(db, user.id)


@router.post("/wishlist/items/{product_id}/move-to-cart", status_code=status.HTTP_201_CREATED)
def move_wishlist_item(product_id: str, payload: WishlistMove, x_cart_token: str = Header(default=""),
                       _csrf=Depends(require_csrf), user: User = Depends(require_customer), db: Session = Depends(get_db)) -> dict:
    item = db.scalar(select(WishlistItem).where(
        WishlistItem.customer_id == user.id, WishlistItem.product_id == product_id
    ))
    if item is None:
        raise HTTPException(404, {"code": "WISHLIST_ITEM_NOT_FOUND", "message": "Wishlist item not found."})
    cart = get_cart(db, x_cart_token)
    cart_input = CartInput(product_id=product_id, **payload.model_dump())
    price, request, _design = validate_item(cart_input, db, user)
    cart_item = CartItem(cart_id=cart.id, product_id=product_id, variant_id=payload.variant_id,
                         quantity=payload.quantity, customization=payload.customization,
                         unit_price=price["unit_price"], design_request_id=request.id if request else None,
                         pricing_snapshot=price)
    db.add(cart_item)
    db.delete(item)
    db.commit()
    return {"cart_item_id": cart_item.id, **price}
