from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import require_csrf, require_verified_customer
from app.core.database import get_db
from app.models import Order, OrderItem, Product, ProductQuestion, ProductReview, User

router = APIRouter(prefix="/products", tags=["product-engagement"])


class ReviewInput(BaseModel):
    rating: int = Field(ge=1, le=5)
    title: str = Field(default="", max_length=120)
    body: str = Field(min_length=5, max_length=3000)


class QuestionInput(BaseModel):
    question: str = Field(min_length=5, max_length=1000)


def engagement_read(product: Product, db: Session) -> dict:
    reviews = list(db.scalars(select(ProductReview).where(
        ProductReview.product_id == product.id, ProductReview.status == "APPROVED"
    ).order_by(ProductReview.created_at.desc())))
    questions = list(db.scalars(select(ProductQuestion).where(
        ProductQuestion.product_id == product.id, ProductQuestion.status == "APPROVED"
    ).order_by(ProductQuestion.created_at.desc())))
    average = round(sum(row.rating for row in reviews) / len(reviews), 1) if reviews else None
    return {
        "average_rating": average, "review_count": len(reviews),
        "reviews": [{"id": row.id, "rating": row.rating, "title": row.title, "body": row.body,
                     "verified_purchase": row.verified_purchase, "created_at": row.created_at} for row in reviews],
        "questions": [{"id": row.id, "question": row.question, "answer": row.answer,
                       "created_at": row.created_at} for row in questions],
    }


@router.get("/{slug}/engagement")
def get_engagement(slug: str, db: Session = Depends(get_db)) -> dict:
    product = db.scalar(select(Product).where(Product.slug == slug, Product.active.is_(True)))
    if product is None:
        raise HTTPException(404, detail="Product unavailable.")
    return engagement_read(product, db)


@router.post("/{product_id}/reviews", status_code=status.HTTP_201_CREATED)
def create_review(product_id: str, payload: ReviewInput, _csrf=Depends(require_csrf),
                  user: User = Depends(require_verified_customer), db: Session = Depends(get_db)) -> dict:
    product = db.get(Product, product_id)
    if product is None or not product.active:
        raise HTTPException(404, detail="Product unavailable.")
    purchase = db.scalar(select(OrderItem.id).join(Order, Order.id == OrderItem.order_id).where(
        OrderItem.product_id == product_id, Order.customer_id == user.id, Order.payment_status == "PAID"
    ).limit(1))
    if purchase is None:
        raise HTTPException(403, detail="Only verified purchasers can review this product.")
    existing = db.scalar(select(ProductReview).where(
        ProductReview.product_id == product_id, ProductReview.customer_id == user.id
    ))
    if existing:
        raise HTTPException(409, detail="You have already reviewed this product.")
    review = ProductReview(product_id=product_id, customer_id=user.id, **payload.model_dump())
    db.add(review); db.commit()
    return {"id": review.id, "verified_purchase": True}


@router.post("/{product_id}/questions", status_code=status.HTTP_201_CREATED)
def create_question(product_id: str, payload: QuestionInput, _csrf=Depends(require_csrf),
                    user: User = Depends(require_verified_customer), db: Session = Depends(get_db)) -> dict:
    if db.get(Product, product_id) is None:
        raise HTTPException(404, detail="Product unavailable.")
    question = ProductQuestion(product_id=product_id, customer_id=user.id, question=payload.question)
    db.add(question); db.commit()
    return {"id": question.id, "status": question.status}
