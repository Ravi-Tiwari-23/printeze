from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.auth.dependencies import require_csrf, require_customer
from app.core.database import get_db
from app.customization.documents import DesignDocumentV1, validate_document
from app.models import ArtworkAsset, Product, SavedDesign, User

router = APIRouter(prefix="/designs", tags=["saved-designs"])


class DesignCreate(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    document: DesignDocumentV1
    preview_key: str | None = Field(default=None, max_length=500)


class DesignUpdate(DesignCreate):
    expected_version: int = Field(ge=1)


def owned_design(db: Session, customer_id: str, design_id: str) -> SavedDesign:
    design = db.scalar(select(SavedDesign).where(SavedDesign.id == design_id, SavedDesign.customer_id == customer_id))
    if design is None:
        raise HTTPException(404, {"code": "DESIGN_NOT_FOUND", "message": "Design not found."})
    return design


def serialize(design: SavedDesign, db: Session) -> dict:
    product = db.get(Product, design.product_id)
    return {**{key: getattr(design, key) for key in ["id", "name", "product_id", "seller_id", "document", "preview_key", "version", "status", "created_at", "updated_at"]},
            "product_slug": product.slug if product else None}


def checked_product(db: Session, document: DesignDocumentV1) -> Product:
    product = db.scalar(select(Product).options(selectinload(Product.print_areas)).where(Product.id == document.product_id))
    if product is None:
        raise HTTPException(422, {"code": "PRODUCT_INVALID", "message": "Design product does not exist."})
    try:
        validate_document(db, document, product)
    except ValueError as error:
        raise HTTPException(422, {"code": "DESIGN_INVALID", "message": str(error)}) from error
    return product


def validate_asset_ownership(db: Session, customer_id: str, document: DesignDocumentV1) -> None:
    asset_ids = {layer.asset_id for canvas in document.canvases for layer in canvas.layers if layer.asset_id}
    if not asset_ids:
        return
    owned_ids = set(db.scalars(select(ArtworkAsset.id).where(
        ArtworkAsset.id.in_(asset_ids), ArtworkAsset.customer_id == customer_id
    )))
    if owned_ids != asset_ids:
        raise HTTPException(422, {"code": "ARTWORK_NOT_OWNED", "message": "One or more artwork assets are unavailable."})


@router.get("")
def list_designs(user: User = Depends(require_customer), db: Session = Depends(get_db)) -> list[dict]:
    designs = db.scalars(select(SavedDesign).where(SavedDesign.customer_id == user.id).order_by(SavedDesign.updated_at.desc()))
    return [serialize(design, db) for design in designs]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_design(payload: DesignCreate, _csrf=Depends(require_csrf), user: User = Depends(require_customer), db: Session = Depends(get_db)) -> dict:
    product = checked_product(db, payload.document)
    validate_asset_ownership(db, user.id, payload.document)
    design = SavedDesign(customer_id=user.id, product_id=product.id, seller_id=product.seller_id,
                         name=payload.name, document=payload.document.model_dump(mode="json"), preview_key=payload.preview_key)
    db.add(design)
    db.commit()
    return serialize(design, db)


@router.get("/{design_id}")
def get_design(design_id: str, user: User = Depends(require_customer), db: Session = Depends(get_db)) -> dict:
    return serialize(owned_design(db, user.id, design_id), db)


@router.put("/{design_id}")
def update_design(design_id: str, payload: DesignUpdate, _csrf=Depends(require_csrf), user: User = Depends(require_customer), db: Session = Depends(get_db)) -> dict:
    design = owned_design(db, user.id, design_id)
    if design.version != payload.expected_version:
        raise HTTPException(409, {"code": "DESIGN_VERSION_CONFLICT", "message": "Reload the newer design before saving."})
    product = checked_product(db, payload.document)
    validate_asset_ownership(db, user.id, payload.document)
    if product.id != design.product_id:
        raise HTTPException(422, {"code": "PRODUCT_IMMUTABLE", "message": "A saved design cannot change product."})
    design.name = payload.name
    design.document = payload.document.model_dump(mode="json")
    design.preview_key = payload.preview_key
    design.version += 1
    db.commit()
    return serialize(design, db)
