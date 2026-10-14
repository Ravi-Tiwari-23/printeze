from decimal import Decimal
from itertools import pairwise

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.catalog.admin import require_admin
from app.catalog.demo import is_demo_product
from app.catalog.router import serialize_product
from app.core.database import get_db
from app.core.storage import media_url, save_upload
from app.models import (
    BulkInquiry,
    BulkPriceTier,
    Category,
    DesignRequest,
    Order,
    PrintArea,
    Product,
    ProductImage,
    ProductVariant,
)

router = APIRouter(prefix="/admin", tags=["catalogue management"], dependencies=[Depends(require_admin)])


class VariantInput(BaseModel):
    sku: str = Field(min_length=1, max_length=100)
    colour: str = Field(default="", max_length=80)
    size: str = Field(default="", max_length=40)
    material: str = Field(default="", max_length=100)
    price_adjustment: Decimal = Field(default=0, ge=0)
    stock_quantity: int = Field(default=0, ge=0)
    active: bool = True


class TierInput(BaseModel):
    min_quantity: int = Field(ge=1)
    max_quantity: int | None = Field(default=None, ge=1)
    unit_price: Decimal = Field(ge=0)
    label: str = Field(default="", max_length=100)
    @model_validator(mode="after")
    def valid_range(self):
        if self.max_quantity is not None and self.max_quantity < self.min_quantity: raise ValueError("Invalid tier range")
        return self


class AreaInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    code: str = Field(min_length=1, max_length=100)
    description: str = ""
    position: dict = Field(default_factory=lambda: {"left":35,"top":32,"width":30,"height":30})
    active: bool = True
    @model_validator(mode="after")
    def safe_region(self):
        for key in ["left", "top", "width", "height"]:
            if not isinstance(self.position.get(key), (int, float)) or not 0 <= self.position[key] <= 100: raise ValueError("Invalid print region")
        if self.position["left"]+self.position["width"] > 100 or self.position["top"]+self.position["height"] > 100: raise ValueError("Print region exceeds image")
        return self


class ImageInput(BaseModel):
    url: str = Field(max_length=1000)
    alt: str = Field(default="", max_length=300)
    role: str = Field(default="Front", max_length=60)
    crop: dict = Field(default_factory=dict)
    sort_order: int = Field(default=0, ge=0)
    is_primary: bool = False
    variant_id: str | None = None
    @model_validator(mode="after")
    def valid_url(self):
        if not (self.url.startswith("/images/") or self.url.startswith("/api/v1/media/") or self.url.startswith("https://")): raise ValueError("Use local product media or an HTTPS image URL")
        if self.crop:
            for key in ["x", "y", "width", "height"]:
                if not isinstance(self.crop.get(key), (int, float)) or not 0 <= self.crop[key] <= 1: raise ValueError("Invalid image crop")
            if not self.crop["width"] or not self.crop["height"] or self.crop["x"] + self.crop["width"] > 1 or self.crop["y"] + self.crop["height"] > 1: raise ValueError("Image crop exceeds source")
        return self


class ProductInput(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=160)
    sku: str = Field(min_length=1, max_length=100)
    category_id: str
    description: str = Field(min_length=3, max_length=20000)
    short_description: str = Field(default="", max_length=300)
    starting_price: Decimal = Field(ge=0, le=10000000)
    compare_at_price: Decimal | None = Field(default=None, ge=0)
    preview_kind: str = Field(default="mug", pattern="^(mug|shirt|cap|id-card|magazine|flyer)$")
    customizable: bool = True
    bulk_available: bool = True
    featured: bool = False
    active: bool = True
    status: str = Field(default="draft", pattern="^(draft|active|archived)$")
    allow_single_order: bool = True
    gift_suitable: bool = True
    business_suitable: bool = True
    track_inventory: bool = False
    minimum_quantity: int = Field(default=1, ge=1)
    quote_threshold: int = Field(default=500, ge=2)
    tags: list[str] = Field(default_factory=list)
    collections: list[str] = Field(default_factory=list)
    options: list[dict] = Field(default_factory=list)
    customization_config: dict = Field(default_factory=lambda: {"modes":["TEXT","PHOTO","LOGO","ARTWORK_UPLOAD","DESIGN_SERVICE"],"fonts":["Modern","Classic","Handwritten","Bold"],"max_text_length":60,"allow_design_service":True})
    specifications: dict = Field(default_factory=dict)
    gift_options: dict = Field(default_factory=dict)
    variants: list[VariantInput] = Field(default_factory=list)
    price_tiers: list[TierInput] = Field(default_factory=list)
    print_areas: list[AreaInput] = Field(default_factory=list)
    media: list[ImageInput] = Field(default_factory=list)
    @model_validator(mode="after")
    def valid_product(self):
        tiers = sorted(self.price_tiers, key=lambda t: t.min_quantity)
        for a, b in pairwise(tiers):
            if a.max_quantity is None or a.max_quantity >= b.min_quantity: raise ValueError("Bulk tiers cannot overlap")
        if sum(i.is_primary for i in self.media) > 1: raise ValueError("Choose one primary image")
        if len({v.sku for v in self.variants}) != len(self.variants): raise ValueError("Variant SKUs must be unique")
        if len({a.code for a in self.print_areas}) != len(self.print_areas): raise ValueError("Print area codes must be unique")
        config = self.customization_config
        if not set(config.get("modes", [])) <= {"TEXT","PHOTO","LOGO","ARTWORK_UPLOAD","DESIGN_SERVICE"}: raise ValueError("Invalid modes")
        if not 1 <= int(config.get("max_text_length", 60)) <= 1000: raise ValueError("Invalid text limit")
        if Decimal(str(config.get("design_service_fee", 0))) < 0 or any(Decimal(str(v)) < 0 for v in config.get("charges", {}).values()): raise ValueError("Invalid charges")
        return self


def commit(db):
    try: db.commit()
    except IntegrityError:
        db.rollback(); raise HTTPException(409, detail="Slug or SKU already exists, or this record is still referenced.")


def find_product(key, db):
    item = db.scalar(select(Product).options(joinedload(Product.category)).where((Product.slug == key) | (Product.id == key)))
    if not item: raise HTTPException(404, detail="Product not found.")
    return item


def apply_product(product, payload, db):
    if not db.get(Category, payload.category_id): raise HTTPException(422, detail="Select an existing category.")
    values = payload.model_dump(exclude={"variants","price_tiers","print_areas","media"})
    for key, value in values.items(): setattr(product, key, value)
    product.active = payload.status == "active" and payload.active
    product.customization_config = {**payload.customization_config, "positions":[a.name for a in payload.print_areas if a.active], "allow_design_service": "DESIGN_SERVICE" in payload.customization_config.get("modes", [])}
    product.price_tiers = [t.model_dump(mode="json") for t in payload.price_tiers]
    product.media = [i.model_dump(mode="json") for i in payload.media]
    # Keep variant IDs stable so carts and order history retain their relationships.
    existing = {v.sku:v for v in product.variants}
    retained = []
    for row in payload.variants:
        variant = existing.pop(row.sku, None) or ProductVariant(product_id=product.id)
        for key, value in row.model_dump().items(): setattr(variant, key, value)
        retained.append(variant)
    for variant in existing.values(): variant.active = False; retained.append(variant)
    product.variants = retained
    product.bulk_tiers.clear(); product.print_areas.clear(); product.images.clear(); db.flush()
    product.bulk_tiers = [BulkPriceTier(**t.model_dump()) for t in payload.price_tiers]
    product.print_areas = [PrintArea(**a.model_dump()) for a in payload.print_areas]
    allowed_ids = {v.id for v in retained if v.id}
    for image in payload.media:
        if image.variant_id and image.variant_id not in allowed_ids: raise HTTPException(422, detail="Image variant must belong to this product.")
    product.images = [ProductImage(**i.model_dump()) for i in payload.media]
    product.category = db.get(Category, payload.category_id)


@router.get("/products")
def products(q: str = "", status: str = "", featured: bool | None = None, category: str = "", low_stock: bool = False, page: int = Query(1, ge=1), db: Session = Depends(get_db)):
    statement = select(Product).options(joinedload(Product.category))
    if q: statement = statement.where(Product.name.ilike(f"%{q}%") | Product.sku.ilike(f"%{q}%"))
    if status: statement = statement.where(Product.status == status)
    if featured is not None: statement = statement.where(Product.featured.is_(featured))
    if category: statement = statement.where(Product.category_id == category)
    if low_stock: statement = statement.where(Product.track_inventory.is_(True), Product.variants.any(ProductVariant.stock_quantity < 5))
    total = db.scalar(select(func.count()).select_from(statement.subquery()))
    return {"items":[serialize_product(p) for p in db.scalars(statement.order_by(Product.updated_at.desc()).offset((page-1)*30).limit(30)).unique()],"total":total}


@router.get("/products/{key}")
def product(key: str, db: Session = Depends(get_db)): return serialize_product(find_product(key, db))


@router.post("/products", status_code=201)
def create_product(payload: ProductInput, db: Session = Depends(get_db)):
    product = Product(); db.add(product)
    apply_product(product, payload, db); commit(db)
    return serialize_product(product)


@router.patch("/products/{key}")
def update_product(key: str, payload: ProductInput, db: Session = Depends(get_db)):
    product = find_product(key, db); apply_product(product, payload, db); commit(db)
    return serialize_product(product)


@router.delete("/products/{key}")
def archive_product(key: str, db: Session = Depends(get_db)):
    product = find_product(key, db); product.active = False; product.status = "archived"; commit(db)
    return {"archived":True}


@router.post("/products/{key}/duplicate", status_code=201)
def duplicate_product(key: str, db: Session = Depends(get_db)):
    original = find_product(key, db); data = serialize_product(original)
    data = {k:v for k,v in data.items() if k in ProductInput.model_fields}
    suffix = __import__('uuid').uuid4().hex[:6]
    data.update(slug=f"{original.slug[:145]}-{suffix}", sku=f"{original.sku or original.slug}-{suffix}", name=f"{original.name[:165]} (copy)", status="draft", active=False)
    data["variants"] = [{**v,"sku":f"{v['sku'][:90]}-{suffix}"} for v in data["variants"]]
    data["media"] = [{**i,"variant_id":None} for i in data["media"]]
    duplicate = Product(is_demo=is_demo_product(original))
    db.add(duplicate)
    apply_product(duplicate, ProductInput.model_validate(data), db)
    commit(db)
    return serialize_product(duplicate)


@router.post("/products/{key}/images", status_code=201)
async def upload_image(key: str, alt: str = "", role: str = "Front", file: UploadFile = File(...), db: Session = Depends(get_db)):
    product = find_product(key, db)
    if file.content_type not in ["image/png","image/jpeg"]: raise HTTPException(415, detail="Product photos must be PNG or JPEG.")
    storage_key, size = await save_upload(file, f"products/{product.id}", public=True)
    image = ProductImage(product_id=product.id, storage_key=storage_key, url=media_url(storage_key), alt=alt[:300] or product.name, role=role[:60], sort_order=len(product.images), is_primary=not product.images)
    db.add(image); commit(db)
    return {"id":image.id, "url":image.url, "alt":image.alt, "role":image.role, "size":size}


@router.delete("/product-images/{image_id}", status_code=204)
def delete_image(image_id: str, db: Session = Depends(get_db)):
    image = db.get(ProductImage, image_id)
    if not image: raise HTTPException(404, detail="Image unavailable.")
    db.delete(image); commit(db)


class CategoryInput(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=120)
    description: str = ""
    parent_id: str | None = None
    image_url: str | None = None
    sort_order: int = 0
    active: bool = True


@router.get("/categories")
def categories(db: Session = Depends(get_db)):
    return [{key:getattr(c,key) for key in ["id","name","slug","description","parent_id","image_url","sort_order","active"]} for c in db.scalars(select(Category).order_by(Category.sort_order))]


@router.post("/categories", status_code=201)
def create_category(payload: CategoryInput, db: Session = Depends(get_db)):
    if payload.parent_id and not db.get(Category, payload.parent_id): raise HTTPException(422, detail="Parent category unavailable.")
    record = Category(**payload.model_dump()); db.add(record); commit(db)
    return {"id":record.id, **payload.model_dump()}


@router.patch("/categories/{category_id}")
def update_category(category_id: str, payload: CategoryInput, db: Session = Depends(get_db)):
    record = db.get(Category, category_id)
    if not record: raise HTTPException(404, detail="Category unavailable.")
    parent = payload.parent_id
    seen = {category_id}
    while parent:
        if parent in seen: raise HTTPException(422, detail="Category hierarchy cannot contain cycles.")
        seen.add(parent); ancestor = db.get(Category, parent)
        if not ancestor: raise HTTPException(422, detail="Parent category unavailable.")
        parent = ancestor.parent_id
    for key,value in payload.model_dump().items(): setattr(record,key,value)
    commit(db); return {"id":record.id, **payload.model_dump()}


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    def count(model, *filters): return db.scalar(select(func.count()).select_from(model).where(*filters))
    return {"active_products":count(Product, Product.status=="active", Product.active.is_(True)), "draft_products":count(Product, Product.status=="draft"), "low_stock_variants":count(ProductVariant, ProductVariant.stock_quantity<5, ProductVariant.active.is_(True), ProductVariant.product_id.in_(select(Product.id).where(Product.track_inventory.is_(True)))), "orders":count(Order), "pending_design_requests":count(DesignRequest, DesignRequest.status.not_in(["APPROVED","COMPLETED"])), "pending_bulk_requests":count(BulkInquiry, BulkInquiry.status.in_(["new","reviewing"])), "recent_activity":[{"name":p.name,"updated_at":p.updated_at} for p in db.scalars(select(Product).order_by(Product.updated_at.desc()).limit(5))]}


@router.get("/orders")
def orders(db: Session = Depends(get_db)):
    return [{"id":o.id,"status":o.status,"customer":o.customer,"total":o.total,"created_at":o.created_at,"items":[i.snapshot for i in o.items]} for o in db.scalars(select(Order).order_by(Order.created_at.desc()).limit(100))]


@router.get("/bulk-requests")
def bulk_requests(db: Session = Depends(get_db)):
    return [{k:getattr(r,k) for k in ["id","customer_name","organization_name","email","mobile","product_slug","quantity","required_date","requirements","status","created_at"]} for r in db.scalars(select(BulkInquiry).order_by(BulkInquiry.created_at.desc()).limit(100))]


class RequestStatus(BaseModel):
    status: str


@router.patch("/bulk-requests/{request_id}")
def bulk_status(request_id: str, payload: RequestStatus, db: Session = Depends(get_db)):
    if payload.status not in ["new","reviewing","quoted","accepted","rejected","completed"]: raise HTTPException(422, detail="Invalid bulk request status.")
    record = db.get(BulkInquiry, request_id)
    if not record: raise HTTPException(404, detail="Bulk request unavailable.")
    record.status=payload.status; commit(db); return {"status":record.status}


@router.patch("/design-requests/{reference}/status")
def design_status(reference: str, payload: RequestStatus, db: Session = Depends(get_db)):
    if payload.status not in ["SUBMITTED","IN_REVIEW","DESIGNING","PROOF_READY","CHANGES_REQUESTED","COMPLETED"]: raise HTTPException(422, detail="Invalid status. Approval must come from the customer proof flow.")
    record=db.scalar(select(DesignRequest).where(DesignRequest.reference==reference))
    if not record: raise HTTPException(404, detail="Design request unavailable.")
    record.status=payload.status; commit(db); return {"status":record.status}
