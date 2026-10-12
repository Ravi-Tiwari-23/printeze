from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import require_active_seller, require_csrf
from app.catalog.admin import require_admin
from app.core.database import get_db
from app.marketplace.print_areas import PrintAreaGeometry
from app.marketplace.products import approved_category, owned_product
from app.models import PrintArea, PrintAreaTemplate, SellerCategory, User

seller_router = APIRouter(prefix="/seller/print-area-templates", tags=["print-area-templates"])
admin_router = APIRouter(prefix="/admin/print-area-templates", tags=["print-area-templates"], dependencies=[Depends(require_admin)])


class TemplateInput(BaseModel):
    category_id: str
    name: str = Field(min_length=2, max_length=160)
    areas: list[PrintAreaGeometry] = Field(min_length=1)


class TemplateCopy(BaseModel):
    product_id: str


def serialize(template: PrintAreaTemplate) -> dict:
    return {"id": template.id, "category_id": template.category_id, "name": template.name, "areas": template.areas}


@admin_router.post("", status_code=status.HTTP_201_CREATED)
def create_template(payload: TemplateInput, db: Session = Depends(get_db)) -> dict:
    template = PrintAreaTemplate(
        category_id=payload.category_id,
        name=payload.name,
        areas=[area.model_dump(mode="json") for area in payload.areas],
    )
    db.add(template)
    db.commit()
    return serialize(template)


@seller_router.get("")
def list_templates(user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> list[dict]:
    category_ids = select(SellerCategory.category_id).where(
        SellerCategory.seller_id == user.id, SellerCategory.status == "APPROVED"
    )
    templates = db.scalars(
        select(PrintAreaTemplate).where(PrintAreaTemplate.active.is_(True), PrintAreaTemplate.category_id.in_(category_ids))
    )
    return [serialize(template) for template in templates]


@seller_router.post("/{template_id}/copy", status_code=status.HTTP_201_CREATED)
def copy_template(template_id: str, payload: TemplateCopy, _csrf=Depends(require_csrf), user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> list[dict]:
    product = owned_product(db, user.id, payload.product_id)
    template = db.get(PrintAreaTemplate, template_id)
    if template is None or not template.active or template.category_id != product.category_id:
        raise HTTPException(404, {"code": "TEMPLATE_NOT_FOUND", "message": "Template is unavailable."})
    approved_category(db, user.id, template.category_id)
    created = []
    for values in template.areas:
        area = PrintArea(product_id=product.id, **PrintAreaGeometry.model_validate(values).model_dump())
        db.add(area)
        created.append(area)
    db.commit()
    return [{"id": area.id, "code": area.code, "view": area.view} for area in created]
