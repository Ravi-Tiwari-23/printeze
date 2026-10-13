from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.catalog.admin import require_admin
from app.core.config import settings
from app.core.database import get_db
from app.models import AuditEvent, Notification, SellerCategory, SellerProfile, User
from app.notifications.outbox import enqueue_email

router = APIRouter(prefix="/admin/sellers", tags=["seller-approvals"], dependencies=[Depends(require_admin)])


class Decision(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)


def get_seller(db: Session, seller_id: str) -> tuple[User, SellerProfile]:
    user = db.get(User, seller_id)
    if user is None or user.role != "SELLER" or user.seller_profile is None:
        raise HTTPException(404, {"code": "SELLER_NOT_FOUND", "message": "Seller not found."})
    return user, user.seller_profile


def response(db: Session, user: User, profile: SellerProfile) -> dict:
    approved = list(db.scalars(
        select(SellerCategory).where(SellerCategory.seller_id == user.id, SellerCategory.status == "APPROVED")
    ))
    return {"id": user.id, "shop_name": profile.shop_name, "owner_name": profile.owner_name,
            "email_verified": user.email_verified, "status": profile.status,
            "approved_categories": sorted(item.category.slug for item in approved)}


def record(db: Session, user: User, action: str, reason: str = "") -> None:
    if action in {"SELLER_APPROVED", "SELLER_REJECTED"}:
        enqueue_email(db, action.lower(), user.email,
                      {"name":user.seller_profile.owner_name,"reason":reason or "Your seller application has been approved.","action_url":f"{settings.frontend_origin}/seller/dashboard"},
                      f"seller-decision:{user.id}:{action}")
    db.add(AuditEvent(actor_type="ADMIN", actor_id=db.info.get("admin_actor_id", "api-key"), action=action,
                      subject_type="SELLER", subject_id=user.id, details={"reason": reason}))
    db.add(Notification(user_id=user.id, audience="SELLER", kind=action,
                        title=action.replace("_", " ").title(), body=reason or "Your seller account status changed.", data={}))


@router.get("")
def list_sellers(db: Session = Depends(get_db)) -> list[dict]:
    users = list(db.scalars(select(User).where(User.role == "SELLER").order_by(User.created_at.desc())))
    return [response(db, user, user.seller_profile) for user in users if user.seller_profile]


@router.post("/{seller_id}/approve")
def approve(seller_id: str, db: Session = Depends(get_db)) -> dict:
    user, profile = get_seller(db, seller_id)
    if not user.email_verified:
        raise HTTPException(409, {"code": "EMAIL_NOT_VERIFIED", "message": "Seller email must be verified first."})
    profile.status = "ACTIVE"
    for membership in db.scalars(select(SellerCategory).where(SellerCategory.seller_id == seller_id)):
        membership.status = "APPROVED"
        membership.approved_at = datetime.now(UTC)
    record(db, user, "SELLER_APPROVED")
    db.commit()
    return response(db, user, profile)


@router.post("/{seller_id}/reject")
def reject(seller_id: str, decision: Decision, db: Session = Depends(get_db)) -> dict:
    user, profile = get_seller(db, seller_id)
    profile.status = "REJECTED"
    record(db, user, "SELLER_REJECTED", decision.reason)
    db.commit()
    return response(db, user, profile)


@router.post("/{seller_id}/suspend")
def suspend(seller_id: str, decision: Decision, db: Session = Depends(get_db)) -> dict:
    user, profile = get_seller(db, seller_id)
    profile.status = "SUSPENDED"
    record(db, user, "SELLER_SUSPENDED", decision.reason)
    db.commit()
    return response(db, user, profile)


@router.post("/{seller_id}/restore")
def restore(seller_id: str, db: Session = Depends(get_db)) -> dict:
    user, profile = get_seller(db, seller_id)
    profile.status = "ACTIVE"
    for membership in db.scalars(select(SellerCategory).where(SellerCategory.seller_id == seller_id)):
        membership.status = "APPROVED"
    record(db, user, "SELLER_RESTORED")
    db.commit()
    return response(db, user, profile)
