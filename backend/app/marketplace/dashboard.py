from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.dependencies import require_active_seller
from app.core.database import get_db
from app.models import PrintJob, Product, SellerCategory, User

router = APIRouter(prefix="/seller/dashboard", tags=["seller-dashboard"])


class StatusCounts(BaseModel):
    total: int = 0
    draft: int = 0
    pending_review: int = 0
    published: int = 0
    archived: int = 0


class WorkCounts(BaseModel):
    total: int = 0
    awaiting_action: int = 0
    in_production: int = 0


class JobCounts(BaseModel):
    total: int = 0
    queued: int = 0
    in_progress: int = 0


class CategoryCounts(BaseModel):
    approved: int
    requested: int


class SellerDashboard(BaseModel):
    shop_name: str
    seller_status: str
    products: StatusCounts
    orders: WorkCounts
    print_jobs: JobCounts
    low_stock_variants: int
    categories: CategoryCounts


@router.get("", response_model=SellerDashboard)
def seller_dashboard(
    user: User = Depends(require_active_seller), db: Session = Depends(get_db)
) -> SellerDashboard:
    category_counts = dict(
        db.execute(
            select(SellerCategory.status, func.count(SellerCategory.id))
            .where(SellerCategory.seller_id == user.id)
            .group_by(SellerCategory.status)
        ).all()
    )
    profile = user.seller_profile
    product_counts = dict(
        db.execute(
            select(Product.status, func.count(Product.id))
            .where(Product.seller_id == user.id)
            .group_by(Product.status)
        ).all()
    )
    job_counts = dict(db.execute(
        select(PrintJob.status, func.count(PrintJob.id))
        .where(PrintJob.seller_id == user.id)
        .group_by(PrintJob.status)
    ).all())
    queued_statuses = {"NEW", "DESIGN_REVIEW", "AWAITING_CUSTOMER_APPROVAL"}
    progress_statuses = {"READY_FOR_PRODUCTION", "IN_PRODUCTION", "QUALITY_CHECK", "PACKED"}
    return SellerDashboard(
        shop_name=profile.shop_name,
        seller_status=profile.status,
        products=StatusCounts(
            total=sum(product_counts.values()),
            draft=product_counts.get("DRAFT", 0),
            pending_review=product_counts.get("PENDING_REVIEW", 0),
            published=product_counts.get("PUBLISHED", 0),
            archived=product_counts.get("ARCHIVED", 0),
        ),
        orders=WorkCounts(),
        print_jobs=JobCounts(
            total=sum(job_counts.values()),
            queued=sum(job_counts.get(value, 0) for value in queued_statuses),
            in_progress=sum(job_counts.get(value, 0) for value in progress_statuses),
        ),
        low_stock_variants=0,
        categories=CategoryCounts(
            approved=category_counts.get("APPROVED", 0),
            requested=category_counts.get("REQUESTED", 0),
        ),
    )
