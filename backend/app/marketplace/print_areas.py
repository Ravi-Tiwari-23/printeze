from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.dependencies import require_active_seller, require_csrf
from app.core.database import get_db
from app.marketplace.products import owned_product
from app.models import PrintArea, User

router = APIRouter(prefix="/seller/products/{product_id}/print-areas", tags=["seller-print-areas"])


class PrintAreaGeometry(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    code: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=100)
    description: str = Field(default="", max_length=1000)
    view: str = Field(min_length=1, max_length=60)
    position: dict[str, float]
    physical_width: Decimal = Field(gt=0, le=10000)
    physical_height: Decimal = Field(gt=0, le=10000)
    unit: str = Field(default="mm", pattern="^(mm|cm|in)$")
    target_dpi: int = Field(default=300, ge=72, le=1200)
    bleed: Decimal = Field(default=0, ge=0)
    safe_margin: Decimal = Field(default=0, ge=0)
    active: bool = True

    @model_validator(mode="after")
    def valid_geometry(self):
        required = {"left", "top", "width", "height"}
        if set(self.position) != required or any(not 0 <= self.position[key] <= 1 for key in required):
            raise ValueError("Normalized bounds must contain left, top, width and height from zero to one")
        if not self.position["width"] or not self.position["height"]:
            raise ValueError("Print area must have positive preview dimensions")
        if self.position["left"] + self.position["width"] > 1 or self.position["top"] + self.position["height"] > 1:
            raise ValueError("Print area exceeds the preview")
        if self.bleed * 2 >= min(self.physical_width, self.physical_height):
            raise ValueError("Bleed consumes the printable area")
        if self.safe_margin * 2 >= min(self.physical_width, self.physical_height):
            raise ValueError("Safe margin consumes the printable area")
        return self


def serialize(area: PrintArea) -> dict:
    return {key: getattr(area, key) for key in ["id", "name", "code", "description", "view", "position", "physical_width", "physical_height", "unit", "target_dpi", "bleed", "safe_margin", "active"]}


def find_area(db: Session, product_id: str, area_id: str) -> PrintArea:
    area = db.scalar(select(PrintArea).where(PrintArea.id == area_id, PrintArea.product_id == product_id))
    if area is None:
        raise HTTPException(404, {"code": "PRINT_AREA_NOT_FOUND", "message": "Print area not found."})
    return area


def save(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(409, {"code": "PRINT_AREA_EXISTS", "message": "This view and code already exist."}) from error


def validate_layer_bounds(area: PrintArea | dict, layer: dict) -> bool:
    """Return whether a normalized design layer stays inside its owning print area."""
    bounds = area.position if isinstance(area, PrintArea) else area["position"]
    return (
        layer.get("width", 0) > 0
        and layer.get("height", 0) > 0
        and layer.get("x", -1) >= bounds["left"]
        and layer.get("y", -1) >= bounds["top"]
        and layer["x"] + layer["width"] <= bounds["left"] + bounds["width"]
        and layer["y"] + layer["height"] <= bounds["top"] + bounds["height"]
    )


@router.get("")
def list_areas(product_id: str, user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> list[dict]:
    product = owned_product(db, user.id, product_id)
    return [serialize(area) for area in product.print_areas]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_area(product_id: str, payload: PrintAreaGeometry, _csrf=Depends(require_csrf), user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    owned_product(db, user.id, product_id)
    area = PrintArea(product_id=product_id, **payload.model_dump())
    db.add(area)
    save(db)
    return serialize(area)


@router.patch("/{area_id}")
def update_area(product_id: str, area_id: str, payload: PrintAreaGeometry, _csrf=Depends(require_csrf), user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    owned_product(db, user.id, product_id)
    area = find_area(db, product_id, area_id)
    for key, value in payload.model_dump().items():
        setattr(area, key, value)
    save(db)
    return serialize(area)


@router.delete("/{area_id}")
def delete_area(product_id: str, area_id: str, _csrf=Depends(require_csrf), user: User = Depends(require_active_seller), db: Session = Depends(get_db)) -> dict:
    owned_product(db, user.id, product_id)
    db.delete(find_area(db, product_id, area_id))
    db.commit()
    return {"deleted": True}
