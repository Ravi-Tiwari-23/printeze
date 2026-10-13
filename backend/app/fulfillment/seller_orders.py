from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import require_active_seller
from app.core.database import get_db
from app.models import Order, OrderItem, PrintJob, User

router = APIRouter(prefix="/seller/orders", tags=["seller-orders"])


@router.get("")
def list_seller_orders(user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    rows = db.execute(
        select(OrderItem, Order, PrintJob)
        .join(Order, Order.id == OrderItem.order_id)
        .outerjoin(PrintJob, PrintJob.order_item_id == OrderItem.id)
        .where(OrderItem.seller_id == user.id)
        .order_by(Order.created_at.desc())
    ).all()
    items = []
    for line, order, job in rows:
        snapshot = line.snapshot or {}
        customer = order.customer or {}
        items.append({
            "id": order.id, "status": order.status, "created_at": order.created_at,
            "product_name": snapshot.get("name", "Custom print product"),
            "quantity": line.quantity, "line_total": line.unit_price * line.quantity,
            "print_job_id": job.id if job else None, "print_job_status": job.status if job else None,
            "shipping_city": customer.get("city", ""), "shipping_postcode": customer.get("postcode", ""),
        })
    return {"items": items, "total": len(items)}
