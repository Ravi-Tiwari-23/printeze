from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user, require_csrf
from app.core.config import settings
from app.core.database import get_db
from app.models import Notification, Order, PrintJob, User
from app.notifications.outbox import enqueue_email

router = APIRouter(prefix="/notifications", tags=["notifications"])


def notify(db: Session, *, user_id: str | None, audience: str, kind: str, title: str,
           body: str, data: dict, dedupe_key: str) -> Notification:
    existing = db.scalar(select(Notification).where(Notification.dedupe_key == dedupe_key))
    if existing:
        return existing
    item = Notification(user_id=user_id, audience=audience, kind=kind, title=title,
                        body=body, data=data, dedupe_key=dedupe_key)
    db.add(item)
    db.flush()
    return item


def job_payload(job: PrintJob, order: Order, link: str) -> dict:
    product = job.product_snapshot or {}
    return {
        "name": (order.customer or {}).get("name", "Customer"),
        "order_id": order.id, "job_id": job.id,
        "product": product.get("name", "Custom print product"),
        "quantity": job.quantity,
        "variant": product.get("variant") or product.get("variant_name") or "Standard",
        "customization": ", ".join((job.design_snapshot or {}).get("views", [])) or "Custom design",
        "total": str(order.total), "delivery": (order.customer or {}).get("address", ""),
        "action_url": link,
    }


def emit_order_confirmed(db: Session, order: Order, jobs: list[PrintJob]) -> None:
    customer_email = (order.customer or {}).get("email")
    customer_id = order.customer_id
    account_url = f"{settings.frontend_origin.rstrip('/')}/account/orders/{order.id}"
    if customer_email:
        payload = job_payload(jobs[0], order, account_url) if jobs else {
            "name": (order.customer or {}).get("name", "Customer"), "order_id": order.id,
            "product": "Custom print order", "quantity": 0, "variant": "", "customization": "",
            "total": str(order.total), "delivery": (order.customer or {}).get("address", ""),
            "action_url": account_url,
        }
        enqueue_email(db, "customer_order_confirmation", customer_email, payload, f"order-confirmed:{order.id}:customer")
        notify(db, user_id=customer_id, audience="CUSTOMER", kind="ORDER_CONFIRMED",
               title="Your order is confirmed", body=f"Order {order.id} is now in production.",
               data={"order_id": order.id, "url": f"/account/orders/{order.id}"},
               dedupe_key=f"notification:order-confirmed:{order.id}:customer")
    enqueue_email(db, "admin_order_confirmation", settings.admin_notification_email,
                  {"name": "Printezy.shop admin", "order_id": order.id, "product": f"{len(jobs)} print jobs",
                   "quantity": sum(job.quantity for job in jobs), "variant": "Marketplace",
                   "customization": "Protected in admin dashboard", "total": str(order.total),
                   "delivery": "Redacted", "action_url": f"{settings.frontend_origin}/admin"},
                  f"order-confirmed:{order.id}:admin")
    notify(db, user_id=None, audience="ADMIN", kind="ORDER_CONFIRMED",
           title="Marketplace order confirmed", body=f"Order {order.id} created {len(jobs)} print jobs.",
           data={"order_id": order.id}, dedupe_key=f"notification:order-confirmed:{order.id}:admin")
    for job in jobs:
        seller = db.get(User, job.seller_id) if job.seller_id else None
        if seller:
            url = f"{settings.frontend_origin.rstrip('/')}/seller/print-jobs/{job.id}"
            payload = job_payload(job, order, url)
            payload["name"] = seller.seller_profile.shop_name if seller.seller_profile else "Print partner"
            payload["delivery"] = "Available in the authenticated seller dashboard"
            payload["total"] = str((job.pricing_snapshot or {}).get("total", ""))
            enqueue_email(db, "seller_new_order", seller.email, payload, f"print-job:{job.id}:seller-new-order")
            notify(db, user_id=seller.id, audience="SELLER", kind="NEW_PRINT_JOB",
                   title="New print order received", body=f"Order {order.id} is ready for review.",
                   data={"order_id": order.id, "print_job_id": job.id,
                         "url": f"/seller/print-jobs/{job.id}"},
                   dedupe_key=f"notification:print-job:{job.id}:seller-new-order")


def emit_job_status_changed(db: Session, job: PrintJob, status: str) -> None:
    template_by_status = {
        "AWAITING_CUSTOMER_APPROVAL": "design_approval_request",
        "SHIPPED": "customer_order_shipped", "DELIVERED": "customer_order_delivered",
        "CANCELLED": "customer_order_cancelled",
    }
    template = template_by_status.get(status)
    if not template:
        return
    order = db.get(Order, job.order_id)
    if not order:
        return
    recipient = (order.customer or {}).get("email")
    if not recipient:
        return
    url = f"{settings.frontend_origin.rstrip('/')}/account/orders/{order.id}"
    enqueue_email(db, template, recipient, job_payload(job, order, url),
                  f"job-status:{job.id}:{status}:customer")
    notify(db, user_id=order.customer_id, audience="CUSTOMER", kind=status,
           title=status.replace("_", " ").title(), body=f"Order {order.id} status was updated.",
           data={"order_id": order.id, "print_job_id": job.id, "url": f"/account/orders/{order.id}"},
           dedupe_key=f"notification:job-status:{job.id}:{status}:customer")


@router.get("")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    items = list(db.scalars(select(Notification).where(or_(
        Notification.user_id == user.id,
        (Notification.user_id.is_(None)) & (Notification.audience == user.role),
    )).order_by(Notification.created_at.desc()).limit(100)))
    return {"items": [{"id": item.id, "kind": item.kind, "title": item.title, "body": item.body,
                       "data": item.data, "read": item.read_at is not None,
                       "created_at": item.created_at} for item in items],
            "unread": sum(item.read_at is None for item in items)}


@router.post("/{notification_id}/read", dependencies=[Depends(require_csrf)])
def read_notification(notification_id: str, user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)) -> dict:
    item = db.scalar(select(Notification).where(Notification.id == notification_id,
                                                Notification.user_id == user.id))
    if item is None:
        raise HTTPException(404, {"code": "NOTIFICATION_NOT_FOUND", "message": "Notification not found."})
    item.read_at = datetime.now(UTC)
    db.commit()
    return {"read": True}
