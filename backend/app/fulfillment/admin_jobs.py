from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import String, cast, select
from sqlalchemy.orm import Session

from app.catalog.admin import require_admin
from app.core.config import settings
from app.core.database import get_db
from app.customization.uploads import private_response
from app.fulfillment.confirmation import TRANSITIONS
from app.models import (
    AuditEvent,
    Category,
    Notification,
    Order,
    PrintJob,
    PrintJobEvent,
    Product,
    ProductionAsset,
    SellerProfile,
    User,
)
from app.notifications.outbox import enqueue_email

router = APIRouter(
    prefix="/admin/print-jobs",
    tags=["admin-print-jobs"],
    dependencies=[Depends(require_admin)],
)


class EscalationRequest(BaseModel):
    note: str = Field(min_length=10, max_length=2000)
    severity: str = Field(default="NORMAL", pattern="^(NORMAL|HIGH|URGENT)$")


def get_job(db: Session, job_id: str) -> PrintJob:
    job = db.get(PrintJob, job_id)
    if job is None:
        raise HTTPException(404, {"code": "PRINT_JOB_NOT_FOUND", "message": "Print job not found."})
    return job


def marketplace_context(db: Session, job: PrintJob) -> tuple[Product | None, SellerProfile | None, Category | None]:
    product = db.get(Product, job.product_id)
    seller = db.get(SellerProfile, job.seller_id) if job.seller_id else None
    category = db.get(Category, product.category_id) if product else None
    return product, seller, category


def summary(db: Session, job: PrintJob) -> dict:
    product, seller, category = marketplace_context(db, job)
    return {
        "id": job.id, "order_id": job.order_id, "seller_id": job.seller_id,
        "seller_name": seller.shop_name if seller else "Printezy.shop",
        "product_id": job.product_id,
        "product_name": (job.product_snapshot or {}).get("name") or (product.name if product else "Product"),
        "category_id": category.id if category else None,
        "category_name": category.name if category else None,
        "status": job.status, "quantity": job.quantity, "created_at": job.created_at,
        "next_statuses": sorted(TRANSITIONS.get(job.status, set())),
    }


@router.get("")
def list_admin_jobs(status: str | None = None, seller_id: str | None = None,
                    category_id: str | None = None, order_id: str | None = None,
                    search: str | None = Query(default=None, max_length=120),
                    db: Session = Depends(get_db)) -> dict:
    statement = select(PrintJob)
    if status:
        statement = statement.where(PrintJob.status == status.upper())
    if seller_id:
        statement = statement.where(PrintJob.seller_id == seller_id)
    if order_id:
        statement = statement.where(cast(PrintJob.order_id, String).like(f"%{order_id}%"))
    if category_id:
        statement = statement.join(Product, Product.id == PrintJob.product_id).where(Product.category_id == category_id)
    if search:
        term = f"%{search.strip()}%"
        statement = statement.where(cast(PrintJob.product_snapshot, String).like(term))
    jobs = list(db.scalars(statement.order_by(PrintJob.created_at.desc())))
    # Deliberately excludes customer names, email, phone, and address from list payloads.
    return {"items": [summary(db, job) for job in jobs], "total": len(jobs)}


@router.get("/{job_id}")
def read_admin_job(job_id: str, db: Session = Depends(get_db)) -> dict:
    job = get_job(db, job_id)
    order = db.get(Order, job.order_id)
    assets = list(db.scalars(select(ProductionAsset).where(ProductionAsset.print_job_id == job.id)))
    events = list(db.scalars(select(PrintJobEvent).where(
        PrintJobEvent.print_job_id == job.id
    ).order_by(PrintJobEvent.created_at)))
    db.add(AuditEvent(actor_type="ADMIN", actor_id=db.info.get("admin_actor_id", "admin-api-key"), action="PRINT_JOB_DETAIL_VIEWED",
                      subject_type="PRINT_JOB", subject_id=job.id,
                      details={"included_customer_data": bool(order)}))
    db.commit()
    return {
        **summary(db, job), "customer": order.customer if order else None,
        "product": job.product_snapshot, "pricing": job.pricing_snapshot, "design": job.design_snapshot,
        "assets": [{"id": asset.id, "view": asset.view, "kind": asset.kind,
                    "download_url": f"/api/v1/admin/print-jobs/{job.id}/assets/{asset.id}"} for asset in assets],
        "events": [{"id": event.id, "from_status": event.from_status, "to_status": event.to_status,
                    "actor_type": event.actor_type, "note": event.note,
                    "created_at": event.created_at} for event in events],
    }


@router.get("/{job_id}/assets/{asset_id}")
def download_admin_asset(job_id: str, asset_id: str, db: Session = Depends(get_db)):
    get_job(db, job_id)
    asset = db.scalar(select(ProductionAsset).where(
        ProductionAsset.id == asset_id, ProductionAsset.print_job_id == job_id
    ))
    if asset is None:
        raise HTTPException(404, {"code": "ASSET_NOT_FOUND", "message": "Production asset not found."})
    db.add(AuditEvent(actor_type="ADMIN", actor_id=db.info.get("admin_actor_id", "admin-api-key"), action="PRODUCTION_ASSET_DOWNLOADED",
                      subject_type="PRINT_JOB", subject_id=job_id, details={"asset_id": asset.id}))
    db.commit()
    return private_response(
        asset.storage_key,
        "application/pdf" if asset.kind.startswith("SPECIFICATION") else "image/png",
    )


@router.post("/{job_id}/escalations", status_code=201)
def escalate_admin_job(job_id: str, payload: EscalationRequest, db: Session = Depends(get_db)) -> dict:
    job = get_job(db, job_id)
    event = PrintJobEvent(print_job_id=job.id, from_status=job.status, to_status=job.status,
                          actor_type="ADMIN", actor_id=db.info.get("admin_actor_id", "admin-api-key"),
                          note=f"{payload.severity} escalation: {payload.note}")
    db.add_all([
        event,
        Notification(user_id=job.seller_id, audience="SELLER", kind="PRINT_JOB_ESCALATED",
                     title=f"{payload.severity.title()} print-job escalation", body=payload.note,
                     data={"print_job_id": job.id, "severity": payload.severity}),
        AuditEvent(actor_type="ADMIN", actor_id=db.info.get("admin_actor_id", "admin-api-key"), action="PRINT_JOB_ESCALATED",
                   subject_type="PRINT_JOB", subject_id=job.id,
                   details={"severity": payload.severity, "note": payload.note}),
    ])
    db.flush()
    seller = db.get(User, job.seller_id) if job.seller_id else None
    if seller:
        enqueue_email(
            db, "seller_escalation", seller.email,
            {"name": seller.seller_profile.shop_name if seller.seller_profile else "Print partner",
             "order_id": job.order_id,
             "product": (job.product_snapshot or {}).get("name", "Custom print product"),
             "quantity": job.quantity, "variant": "", "customization": payload.note,
             "total": "", "delivery": "Redacted",
             "action_url": f"{settings.frontend_origin.rstrip('/')}/seller/print-jobs/{job.id}"},
            f"print-job-escalation:{job.id}:{event.id}:seller",
        )
    db.commit()
    return {"escalated": True, "event_id": event.id}
