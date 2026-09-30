from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import BulkSolution, Category, ProductCollection
from app.schemas.catalog import BulkSolutionRead, CollectionRead

router = APIRouter(tags=["commerce"])


@router.get("/collections/", response_model=list[CollectionRead])
def list_collections(kind: str | None = Query(default=None, max_length=40), db: Session = Depends(get_db)):
    statement = select(ProductCollection).where(ProductCollection.active.is_(True))
    if kind:
        statement = statement.where(ProductCollection.kind == kind)
    return list(db.scalars(statement.order_by(ProductCollection.sort_order, ProductCollection.name)))


@router.get("/bulk-solutions/", response_model=list[BulkSolutionRead])
def list_bulk_solutions(db: Session = Depends(get_db)):
    return list(db.scalars(select(BulkSolution).where(BulkSolution.active.is_(True)).order_by(BulkSolution.sort_order)))


@router.get("/categories/")
def categories(db: Session = Depends(get_db)):
    return [{"id":c.id,"name":c.name,"slug":c.slug,"description":c.description,"parent_id":c.parent_id,"image_url":c.image_url} for c in db.scalars(select(Category).where(Category.active.is_(True)).order_by(Category.sort_order, Category.name))]
