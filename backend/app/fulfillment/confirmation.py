import secrets
from dataclasses import dataclass

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.fulfillment.exports import export_production_assets
from app.models import (
    Order,
    PaymentEvent,
    PrintJob,
    PrintJobEvent,
    Product,
    ProductVariant,
    SavedDesign,
)


class VerifiedPaymentEvent(BaseModel):
    event_id: str
    payment_intent_id: str
    status: str
    signature_verified: bool
    payload: dict = Field(default_factory=dict)


@dataclass(frozen=True)
class ConfirmationResult:
    order_id: str
    confirmed: bool
    duplicate: bool
    print_job_ids: list[str]


router = APIRouter(prefix="/payments", tags=["payments"])


TRANSITIONS = {"NEW": {"DESIGN_REVIEW", "READY_FOR_PRODUCTION", "CANCELLED"}, "DESIGN_REVIEW": {"AWAITING_CUSTOMER_APPROVAL", "READY_FOR_PRODUCTION", "CANCELLED"},
               "AWAITING_CUSTOMER_APPROVAL": {"READY_FOR_PRODUCTION", "CANCELLED"}, "READY_FOR_PRODUCTION": {"IN_PRODUCTION", "CANCELLED"},
               "IN_PRODUCTION": {"QUALITY_CHECK"}, "QUALITY_CHECK": {"PACKED", "IN_PRODUCTION"}, "PACKED": {"SHIPPED"},
               "SHIPPED": {"DELIVERED"}, "DELIVERED": {"COMPLETED"}, "COMPLETED": set(), "CANCELLED": set()}


def transition_job(db: Session, job: PrintJob, to_status: str, actor_type: str, actor_id: str | None = None, note: str = "") -> None:
    if to_status not in TRANSITIONS.get(job.status, set()):
        raise ValueError(f"Cannot transition print job from {job.status} to {to_status}")
    previous = job.status; job.status = to_status; job.version += 1
    db.add(PrintJobEvent(print_job_id=job.id, from_status=previous, to_status=to_status,
                         actor_type=actor_type, actor_id=actor_id, note=note))
    from app.notifications.events import emit_job_status_changed

    emit_job_status_changed(db, job, to_status)


def confirm_payment(db: Session, event: VerifiedPaymentEvent) -> ConfirmationResult:
    existing = db.scalar(select(PaymentEvent).where(PaymentEvent.provider_event_id == event.event_id))
    if existing:
        order = db.scalar(select(Order).where(Order.payment_intent_id == event.payment_intent_id))
        jobs = list(db.scalars(select(PrintJob.id).where(PrintJob.order_id == order.id))) if order else []
        return ConfirmationResult(order.id if order else "", bool(order and order.status == "confirmed"), True, jobs)
    if not event.signature_verified or event.status != "PAID":
        return ConfirmationResult("", False, False, [])
    order = db.scalar(select(Order).where(Order.payment_intent_id == event.payment_intent_id))
    if order is None:
        raise ValueError("Payment intent does not match an order")
    db.add(PaymentEvent(provider_event_id=event.event_id, payment_intent_id=event.payment_intent_id,
                        event_type="PAYMENT_CONFIRMED", payload=event.payload)); db.flush()
    job_ids = []
    created_jobs = []
    for item in order.items:
        product = db.get(Product, item.product_id)
        variant_id = item.snapshot.get("variant_id")
        if product.track_inventory:
            changed = db.execute(update(ProductVariant).where(ProductVariant.id == variant_id,
                                ProductVariant.stock_quantity >= item.quantity).values(
                                stock_quantity=ProductVariant.stock_quantity - item.quantity))
            if changed.rowcount != 1:
                raise ValueError("Insufficient inventory during payment confirmation")
        design = db.get(SavedDesign, item.saved_design_id) if item.saved_design_id else None
        if design: design.status = "ORDERED"
        job = PrintJob(order_id=order.id, order_item_id=item.id, seller_id=item.seller_id,
                       product_id=item.product_id, variant_id=variant_id, saved_design_id=item.saved_design_id,
                       quantity=item.quantity, product_snapshot=item.snapshot, pricing_snapshot=item.pricing_snapshot,
                       design_snapshot=design.document if design else {})
        db.add(job); db.flush(); job_ids.append(job.id); created_jobs.append(job)
        db.add(PrintJobEvent(print_job_id=job.id, from_status=None, to_status="NEW", actor_type="SYSTEM", actor_id=event.event_id))
        export_production_assets(db, job, product.print_areas)
    order.status = "confirmed"; order.payment_status = "PAID"
    from app.notifications.events import emit_order_confirmed

    emit_order_confirmed(db, order, created_jobs)
    try: db.commit()
    except IntegrityError:
        db.rollback()
        return confirm_payment(db, event)
    return ConfirmationResult(order.id, True, False, job_ids)


class DevelopmentConfirmation(BaseModel):
    payment_intent_id: str


@router.post("/development/confirm")
def confirm_development_payment(payload: DevelopmentConfirmation, db: Session = Depends(get_db)) -> dict:
    if settings.app_env == "production":
        raise HTTPException(404, {"code": "NOT_FOUND", "message": "Endpoint not found."})
    result = confirm_payment(db, VerifiedPaymentEvent(
        event_id=f"dev_event_{secrets.token_urlsafe(16)}", payment_intent_id=payload.payment_intent_id,
        status="PAID", signature_verified=True, payload={"source": "development-confirmation"},
    ))
    return {"order_id": result.order_id, "confirmed": result.confirmed, "print_job_ids": result.print_job_ids}
