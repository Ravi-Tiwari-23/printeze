from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import String, cast, or_, select
from sqlalchemy.orm import Session

from app.auth.dependencies import require_active_seller, require_csrf
from app.core.config import settings
from app.core.database import get_db
from app.customization.uploads import private_response
from app.fulfillment.confirmation import TRANSITIONS, transition_job
from app.models import (
    AuditEvent,
    Notification,
    Order,
    PrintJob,
    PrintJobEvent,
    ProductionAsset,
    User,
)
from app.notifications.outbox import enqueue_email

router = APIRouter(prefix="/seller/print-jobs", tags=["seller-print-jobs"])


class TransitionRequest(BaseModel):
    to_status: str = Field(min_length=2, max_length=40)
    note: str = Field(default="", max_length=1000)


class ProblemRequest(BaseModel):
    note: str = Field(min_length=10, max_length=2000)


def owned_job(db: Session, job_id: str, seller_id: str) -> PrintJob:
    job = db.scalar(select(PrintJob).where(PrintJob.id == job_id, PrintJob.seller_id == seller_id))
    if job is None:
        raise HTTPException(404, {"code": "PRINT_JOB_NOT_FOUND", "message": "Print job not found."})
    return job


def job_summary(job: PrintJob) -> dict:
    product = job.product_snapshot or {}
    return {
        "id": job.id, "order_id": job.order_id, "status": job.status, "quantity": job.quantity,
        "product_name": product.get("name", "Custom print product"),
        "variant": product.get("variant") or product.get("variant_name"),
        "created_at": job.created_at, "updated_at": job.updated_at,
        "next_statuses": sorted(TRANSITIONS.get(job.status, set())),
    }


def job_detail(db: Session, job: PrintJob) -> dict:
    order = db.get(Order, job.order_id)
    assets = list(db.scalars(select(ProductionAsset).where(
        ProductionAsset.print_job_id == job.id
    ).order_by(ProductionAsset.view, ProductionAsset.kind)))
    events = list(db.scalars(select(PrintJobEvent).where(
        PrintJobEvent.print_job_id == job.id
    ).order_by(PrintJobEvent.created_at)))
    return {
        **job_summary(job),
        "order": {"id": order.id, "created_at": order.created_at,
                  "shipping_city": (order.customer or {}).get("city", ""),
                  "shipping_postcode": (order.customer or {}).get("postcode", "")} if order else None,
        "product": job.product_snapshot, "pricing": job.pricing_snapshot, "design": job.design_snapshot,
        "assets": [{"id": asset.id, "view": asset.view, "kind": asset.kind,
                    "width_px": asset.width_px, "height_px": asset.height_px, "dpi": asset.dpi,
                    "download_url": f"/api/v1/seller/print-jobs/{job.id}/assets/{asset.id}"}
                   for asset in assets],
        "events": [{"id": event.id, "from_status": event.from_status,
                    "to_status": event.to_status, "actor_type": event.actor_type,
                    "note": event.note, "created_at": event.created_at} for event in events],
    }


@router.get("")
def list_seller_jobs(job_status: str | None = Query(default=None, alias="status"),
                     search: str | None = Query(default=None, max_length=120),
                     user: User = Depends(require_active_seller),
                     db: Session = Depends(get_db)) -> dict:
    statement = select(PrintJob).where(PrintJob.seller_id == user.id)
    if job_status:
        statement = statement.where(PrintJob.status == job_status.upper())
    if search:
        term = f"%{search.strip()}%"
        statement = statement.where(or_(
            cast(PrintJob.id, String).like(term), cast(PrintJob.order_id, String).like(term),
            cast(PrintJob.product_snapshot, String).like(term),
        ))
    jobs = list(db.scalars(statement.order_by(PrintJob.created_at.desc())))
    return {"items": [job_summary(job) for job in jobs], "total": len(jobs)}


@router.get("/{job_id}")
def read_seller_job(job_id: str, user: User = Depends(require_active_seller),
                    db: Session = Depends(get_db)) -> dict:
    return job_detail(db, owned_job(db, job_id, user.id))


@router.get("/{job_id}/assets/{asset_id}")
def download_production_asset(job_id: str, asset_id: str,
                              user: User = Depends(require_active_seller),
                              db: Session = Depends(get_db)):
    owned_job(db, job_id, user.id)
    asset = db.scalar(select(ProductionAsset).where(
        ProductionAsset.id == asset_id, ProductionAsset.print_job_id == job_id
    ))
    if asset is None:
        raise HTTPException(404, {"code": "ASSET_NOT_FOUND", "message": "Production asset not found."})
    return private_response(
        asset.storage_key,
        "application/pdf" if asset.kind.startswith("SPECIFICATION") else "image/png",
    )


@router.post("/{job_id}/transition", dependencies=[Depends(require_csrf)])
def transition_seller_job(job_id: str, payload: TransitionRequest,
                          user: User = Depends(require_active_seller),
                          db: Session = Depends(get_db)) -> dict:
    job = owned_job(db, job_id, user.id)
    try:
        transition_job(db, job, payload.to_status.upper(), "SELLER", user.id, payload.note)
    except ValueError as error:
        raise HTTPException(409, {"code": "INVALID_PRINT_JOB_TRANSITION", "message": str(error)}) from error
    db.commit()
    db.refresh(job)
    return job_detail(db, job)


@router.post("/{job_id}/problems", dependencies=[Depends(require_csrf)], status_code=201)
def report_seller_job_problem(job_id: str, payload: ProblemRequest,
                              user: User = Depends(require_active_seller),
                              db: Session = Depends(get_db)) -> dict:
    job = owned_job(db, job_id, user.id)
    event = PrintJobEvent(print_job_id=job.id, from_status=job.status, to_status=job.status,
                          actor_type="SELLER", actor_id=user.id,
                          note=f"Problem reported: {payload.note}")
    db.add_all([
        event,
        Notification(audience="ADMIN", kind="PRINT_JOB_PROBLEM",
                     title="Seller reported a print-job problem", body=payload.note,
                     data={"print_job_id": job.id, "seller_id": user.id, "status": job.status}),
        AuditEvent(actor_type="SELLER", actor_id=user.id, action="PRINT_JOB_PROBLEM_REPORTED",
                   subject_type="PRINT_JOB", subject_id=job.id,
                   details={"note": payload.note, "status": job.status}),
    ])
    db.flush()
    enqueue_email(
        db, "admin_fulfilment_issue", settings.admin_notification_email,
        {"name": "Printezy.shop admin", "order_id": job.order_id,
         "product": (job.product_snapshot or {}).get("name", "Custom print product"),
         "quantity": job.quantity, "variant": "", "customization": payload.note,
         "total": "", "delivery": "Redacted",
         "action_url": f"{settings.frontend_origin.rstrip('/')}/admin"},
        f"print-job-problem:{job.id}:{event.id}:admin",
    )
    db.commit()
    return {"reported": True, "event_id": event.id}
