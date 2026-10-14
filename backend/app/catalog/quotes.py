import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.catalog.demo import is_demo_product
from app.core.database import get_db
from app.models import BulkInquiry, BulkInquiryItem, Product
from app.schemas.quotes import QuoteCreated, QuoteRequest

router = APIRouter(prefix="/quotes", tags=["quotes"])


@router.post("/", response_model=QuoteCreated, status_code=status.HTTP_201_CREATED)
def request_quote(payload: QuoteRequest, db: Session = Depends(get_db)) -> QuoteCreated:
    product_slugs = [item.product_slug for item in payload.items]
    products = list(db.scalars(select(Product).where(Product.slug.in_(product_slugs), Product.active.is_(True))))
    if any(is_demo_product(product) for product in products):
        raise HTTPException(status_code=409, detail={"code": "DEMO_PREVIEW", "message": "Demo previews are not available for bulk quotes."})
    available = {product.slug for product in products if product.bulk_available}
    if set(product_slugs) != available:
        raise HTTPException(status_code=404, detail={"code":"PRODUCT_NOT_FOUND","message":"One or more products are not available for a bulk quote."})
    first = payload.items[0]
    inquiry = BulkInquiry(
        id=str(uuid.uuid4()), customer_name=payload.customer_name, organization_name=payload.organization_name,
        organization_type=payload.organization_type, email=str(payload.email), mobile=payload.mobile,
        product_slug=first.product_slug, quantity=first.quantity,
        required_date=payload.required_date.isoformat() if payload.required_date else None,
        delivery_location=payload.delivery_location, requirements=payload.requirements,
    )
    inquiry.items = [
        BulkInquiryItem(
            id=str(uuid.uuid4()), product_slug=item.product_slug, quantity=item.quantity,
            variants=item.variants, customization_mode=item.customization_mode,
        ) for item in payload.items
    ]
    db.add(inquiry)
    db.commit()
    return QuoteCreated(id=inquiry.id, status=inquiry.status, message="Your request has been sent. Our print team will be in touch.")
