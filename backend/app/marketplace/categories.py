from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import require_csrf, require_seller
from app.core.database import get_db
from app.models import Category, SellerCategory, User

router = APIRouter(prefix="/seller/categories", tags=["seller-categories"])


class CategoryRequest(BaseModel):
    category_slugs: list[str] = Field(min_length=1)


def serialize_available(db: Session) -> list[dict]:
    categories = list(
        db.scalars(select(Category).where(Category.active.is_(True)).order_by(Category.sort_order, Category.name))
    )
    children: dict[str, list[dict]] = {}
    for category in categories:
        if category.parent_id:
            children.setdefault(category.parent_id, []).append({"id": category.id, "slug": category.slug, "name": category.name})
    return [
        {"id": category.id, "slug": category.slug, "name": category.name, "children": children.get(category.id, [])}
        for category in categories
        if category.parent_id is None
    ]


def serialize_memberships(db: Session, seller_id: str) -> dict:
    rows = db.execute(
        select(SellerCategory, Category)
        .join(Category, Category.id == SellerCategory.category_id)
        .where(SellerCategory.seller_id == seller_id)
        .order_by(Category.slug)
    ).all()
    return {"available": serialize_available(db), "selected": [{
        "slug": category.slug, "name": category.name,
        "parent_name": db.scalar(select(Category.name).where(Category.id == category.parent_id)) if category.parent_id else None,
        "status": membership.status,
    } for membership, category in rows]}


def create_memberships(db: Session, seller_id: str, slugs: list[str]) -> None:
    categories = list(db.scalars(select(Category).where(Category.slug.in_(slugs))))
    existing_ids = set(db.scalars(select(SellerCategory.category_id).where(SellerCategory.seller_id == seller_id)))
    for category in categories:
        if category.id not in existing_ids:
            db.add(SellerCategory(seller_id=seller_id, category_id=category.id))


@router.get("")
def list_seller_categories(user: User = Depends(require_seller), db: Session = Depends(get_db)) -> dict:
    return serialize_memberships(db, user.id)


@router.post("/requests", status_code=status.HTTP_201_CREATED)
def request_categories(
    payload: CategoryRequest,
    _csrf=Depends(require_csrf),
    user: User = Depends(require_seller),
    db: Session = Depends(get_db),
) -> dict:
    slugs = list(dict.fromkeys(slug.strip().lower() for slug in payload.category_slugs))
    found = set(db.scalars(select(Category.slug).where(Category.slug.in_(slugs))))
    if found != set(slugs):
        raise HTTPException(422, {"code": "CATEGORY_INVALID", "message": "One or more categories are invalid."})
    create_memberships(db, user.id, slugs)
    db.commit()
    return serialize_memberships(db, user.id)
