from typing import Literal

from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session

from app.marketplace.print_areas import validate_layer_bounds
from app.models import Product


class DesignLayerV1(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    kind: Literal["text", "image"]
    print_area_id: str | None = None
    x: float
    y: float
    width: float = Field(gt=0)
    height: float = Field(gt=0)
    rotation: float = Field(default=0, ge=-360, le=360)
    text: str | None = Field(default=None, max_length=2000)
    asset_id: str | None = None
    style: dict = Field(default_factory=dict)


class DesignCanvasV1(BaseModel):
    view: str = Field(min_length=1, max_length=60)
    layers: list[DesignLayerV1] = Field(default_factory=list)


class DesignDocumentV1(BaseModel):
    version: Literal[1] = 1
    product_id: str
    seller_id: str | None = None
    variant_id: str | None = None
    colour: str = ""
    preview_reference: str | None = None
    approval_state: str = "DRAFT"
    canvases: list[DesignCanvasV1] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_views_and_layers(self):
        if len({canvas.view for canvas in self.canvases}) != len(self.canvases):
            raise ValueError("Canvas views must be unique")
        layer_ids = [layer.id for canvas in self.canvases for layer in canvas.layers]
        if len(set(layer_ids)) != len(layer_ids):
            raise ValueError("Layer IDs must be unique")
        return self


def validate_document(db: Session, document: DesignDocumentV1, product: Product) -> None:
    areas = {area.id: area for area in product.print_areas if area.active}
    for canvas in document.canvases:
        for layer in canvas.layers:
            area = areas.get(layer.print_area_id) if layer.print_area_id else None
            if area is not None:
                if not validate_layer_bounds(area, layer.model_dump()):
                    raise ValueError(f"Layer {layer.id} exceeds its print area")
            elif not (0 <= layer.x <= 1 and 0 <= layer.y <= 1 and layer.x + layer.width <= 1 and layer.y + layer.height <= 1):
                raise ValueError(f"Layer {layer.id} exceeds its canvas")
