from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import require_customer
from app.core.database import get_db
from app.models import Order, PrintJob, PrintJobEvent, User

router = APIRouter(prefix="/account/orders", tags=["customer-orders"])


def owned_order(db: Session, order_id: str, customer_id: str) -> Order:
    order = db.scalar(select(Order).where(Order.id == order_id, Order.customer_id == customer_id))
    if order is None:
        raise HTTPException(404, {"code": "ORDER_NOT_FOUND", "message": "Order not found."})
    return order


def order_summary(db: Session, order: Order) -> dict:
    jobs = list(db.scalars(select(PrintJob).where(PrintJob.order_id == order.id)))
    return {
        "id": order.id, "status": order.status, "payment_status": order.payment_status,
        "total": str(order.total), "created_at": order.created_at,
        "items": [{"id": item.id, "product_id": item.product_id,
                   "product_name": (item.snapshot or {}).get("name", "Custom print product"),
                   "quantity": item.quantity, "unit_price": str(item.unit_price),
                   "saved_design_id": item.saved_design_id} for item in order.items],
        "fulfilment": [{"id": job.id, "status": job.status, "quantity": job.quantity,
                         "product_name": (job.product_snapshot or {}).get("name", "Custom print product")}
                        for job in jobs],
    }


@router.get("")
def list_customer_orders(user: User = Depends(require_customer),
                         db: Session = Depends(get_db)) -> dict:
    orders = list(db.scalars(select(Order).where(
        Order.customer_id == user.id
    ).order_by(Order.created_at.desc())))
    return {"items": [order_summary(db, order) for order in orders], "total": len(orders)}


@router.get("/{order_id}")
def read_customer_order(order_id: str, user: User = Depends(require_customer),
                        db: Session = Depends(get_db)) -> dict:
    order = owned_order(db, order_id, user.id)
    result = order_summary(db, order)
    job_ids = [job["id"] for job in result["fulfilment"]]
    events = list(db.scalars(select(PrintJobEvent).where(
        PrintJobEvent.print_job_id.in_(job_ids)
    ).order_by(PrintJobEvent.created_at))) if job_ids else []
    result["delivery"] = {
        key: (order.customer or {}).get(key, "")
        for key in ("name", "address", "city", "postcode")
    }
    result["timeline"] = [{"id": event.id, "print_job_id": event.print_job_id,
                           "status": event.to_status, "created_at": event.created_at}
                          for event in events]
    return result
