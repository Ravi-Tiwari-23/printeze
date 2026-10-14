import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    parent_id: Mapped[str | None] = mapped_column(ForeignKey("categories.id", ondelete="RESTRICT"), nullable=True, index=True)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (CheckConstraint("starting_price >= 0", name="product_price_positive"), CheckConstraint("minimum_quantity >= 1", name="product_moq_positive"))

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    seller_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    category_id: Mapped[str] = mapped_column(ForeignKey("categories.id", ondelete="RESTRICT"), index=True)
    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(180), index=True)
    description: Mapped[str] = mapped_column(Text)
    starting_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    preview_kind: Mapped[str] = mapped_column(String(30))
    options: Mapped[list[dict]] = mapped_column(JSON, default=list)
    media: Mapped[list[dict]] = mapped_column(JSON, default=list)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    collections: Mapped[list[str]] = mapped_column(JSON, default=list)
    customization_config: Mapped[dict] = mapped_column(JSON, default=dict)
    price_tiers: Mapped[list[dict]] = mapped_column(JSON, default=list)
    gift_options: Mapped[dict] = mapped_column(JSON, default=dict)
    quote_threshold: Mapped[int] = mapped_column(Integer, default=500, nullable=False)
    customizable: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    bulk_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0", nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    category: Mapped[Category] = relationship(back_populates="products")
    seller: Mapped["User | None"] = relationship(foreign_keys=[seller_id])  # noqa: F821
    sku: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True)
    short_description: Mapped[str] = mapped_column(Text, default="", server_default="")
    compare_at_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", server_default="active", index=True)
    allow_single_order: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    gift_suitable: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    business_suitable: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    track_inventory: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    minimum_quantity: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    specifications: Mapped[dict] = mapped_column(JSON, default=dict, server_default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    images: Mapped[list["ProductImage"]] = relationship(cascade="all, delete-orphan", order_by="ProductImage.sort_order", lazy="selectin")
    variants: Mapped[list["ProductVariant"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    bulk_tiers: Mapped[list["BulkPriceTier"]] = relationship(cascade="all, delete-orphan", order_by="BulkPriceTier.min_quantity", lazy="selectin")
    print_areas: Mapped[list["PrintArea"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    mockups: Mapped[list["ProductMockup"]] = relationship(
        cascade="all, delete-orphan", order_by="ProductMockup.sort_order", lazy="selectin"
    )
    promotions: Mapped[list["Promotion"]] = relationship(cascade="all, delete-orphan", lazy="selectin")  # noqa: F821


class ProductReview(Base):
    __tablename__ = "product_reviews"
    __table_args__ = (UniqueConstraint("product_id", "customer_id", name="uq_product_customer_review"),)
    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    rating: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(120), default="")
    body: Mapped[str] = mapped_column(Text)
    verified_purchase: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    status: Mapped[str] = mapped_column(String(20), default="APPROVED", server_default="APPROVED", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ProductQuestion(Base):
    __tablename__ = "product_questions"
    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="PENDING", server_default="PENDING", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ProductVariant(Base):
    __tablename__ = "product_variants"
    __table_args__ = (CheckConstraint("stock_quantity >= 0", name="variant_stock_positive"), CheckConstraint("price_adjustment >= 0", name="variant_price_positive"))
    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    sku: Mapped[str] = mapped_column(String(100), unique=True)
    colour: Mapped[str] = mapped_column(String(80), default="")
    size: Mapped[str] = mapped_column(String(40), default="")
    material: Mapped[str] = mapped_column(String(100), default="")
    price_adjustment: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    stock_quantity: Mapped[int] = mapped_column(Integer, default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class ProductImage(Base):
    __tablename__ = "product_images"
    __table_args__ = (Index("one_primary_product_image", "product_id", unique=True, sqlite_where=text("is_primary = 1"), postgresql_where=text("is_primary = true")),)
    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    variant_id: Mapped[str | None] = mapped_column(ForeignKey("product_variants.id", ondelete="SET NULL"), nullable=True, index=True)
    url: Mapped[str] = mapped_column(String(1000))
    storage_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    alt: Mapped[str] = mapped_column(String(300), default="")
    role: Mapped[str] = mapped_column(String(60), default="Front")
    crop: Mapped[dict] = mapped_column(JSON, default=dict, server_default="{}")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)


class ProductMockup(Base):
    __tablename__ = "product_mockups"
    __table_args__ = (
        UniqueConstraint("product_id", "view", "colour", "variant_id", name="uq_product_mockup_view"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    variant_id: Mapped[str | None] = mapped_column(
        ForeignKey("product_variants.id", ondelete="SET NULL"), nullable=True, index=True
    )
    view: Mapped[str] = mapped_column(String(60))
    colour: Mapped[str] = mapped_column(String(80), default="", server_default="")
    image_url: Mapped[str] = mapped_column(String(1000))
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class BulkPriceTier(Base):
    __tablename__ = "bulk_price_tiers"
    __table_args__ = (CheckConstraint("min_quantity >= 1", name="tier_min_positive"), CheckConstraint("max_quantity IS NULL OR max_quantity >= min_quantity", name="tier_range_valid"), CheckConstraint("unit_price >= 0", name="tier_price_positive"))
    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    min_quantity: Mapped[int] = mapped_column(Integer)
    max_quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    label: Mapped[str] = mapped_column(String(100), default="")


class PrintArea(Base):
    __tablename__ = "print_areas"
    __table_args__ = (UniqueConstraint("product_id", "view", "code", name="uq_print_area_view_code"),)
    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    code: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text, default="")
    view: Mapped[str] = mapped_column(String(60), default="Front", server_default="Front")
    position: Mapped[dict] = mapped_column(JSON, default=dict)
    physical_width: Mapped[Decimal] = mapped_column(Numeric(10, 3), default=100, server_default="100")
    physical_height: Mapped[Decimal] = mapped_column(Numeric(10, 3), default=100, server_default="100")
    unit: Mapped[str] = mapped_column(String(10), default="mm", server_default="mm")
    target_dpi: Mapped[int] = mapped_column(Integer, default=300, server_default="300")
    bleed: Mapped[Decimal] = mapped_column(Numeric(10, 3), default=0, server_default="0")
    safe_margin: Mapped[Decimal] = mapped_column(Numeric(10, 3), default=0, server_default="0")
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Cart(Base):
    __tablename__ = "carts"
    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    items: Mapped[list["CartItem"]] = relationship(cascade="all, delete-orphan", lazy="selectin")


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (CheckConstraint("quantity >= 1", name="cart_quantity_positive"),)
    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    cart_id: Mapped[str] = mapped_column(ForeignKey("carts.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    variant_id: Mapped[str | None] = mapped_column(ForeignKey("product_variants.id", ondelete="RESTRICT"), nullable=True)
    design_request_id: Mapped[str | None] = mapped_column(ForeignKey("design_requests.id", ondelete="RESTRICT"), nullable=True)
    saved_design_id: Mapped[str | None] = mapped_column(ForeignKey("saved_designs.id", ondelete="RESTRICT"), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    customization: Mapped[dict] = mapped_column(JSON, default=dict)
    pricing_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    cart_id: Mapped[str] = mapped_column(ForeignKey("carts.id", ondelete="RESTRICT"), index=True)
    customer_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(40), default="awaiting_payment", index=True)
    customer: Mapped[dict] = mapped_column(JSON)
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    payment_provider: Mapped[str | None] = mapped_column(String(30), nullable=True)
    payment_intent_id: Mapped[str | None] = mapped_column(String(120), nullable=True, unique=True)
    payment_status: Mapped[str] = mapped_column(String(30), default="NOT_STARTED", server_default="NOT_STARTED")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    items: Mapped[list["OrderItem"]] = relationship(cascade="all, delete-orphan", lazy="selectin")


class OrderItem(Base):
    __tablename__ = "order_items"
    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    seller_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    saved_design_id: Mapped[str | None] = mapped_column(ForeignKey("saved_designs.id", ondelete="RESTRICT"), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    snapshot: Mapped[dict] = mapped_column(JSON)
    pricing_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)


class BulkInquiry(Base):
    __tablename__ = "bulk_inquiries"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_name: Mapped[str] = mapped_column(String(140))
    organization_name: Mapped[str] = mapped_column(String(180))
    organization_type: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(254), index=True)
    mobile: Mapped[str] = mapped_column(String(20))
    product_slug: Mapped[str] = mapped_column(String(160), index=True)
    quantity: Mapped[int] = mapped_column(Integer)
    required_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    delivery_location: Mapped[str] = mapped_column(String(240))
    requirements: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="new", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    items: Mapped[list["BulkInquiryItem"]] = relationship(back_populates="inquiry", cascade="all, delete-orphan")


class BulkInquiryItem(Base):
    __tablename__ = "bulk_inquiry_items"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    inquiry_id: Mapped[str] = mapped_column(ForeignKey("bulk_inquiries.id", ondelete="CASCADE"), index=True)
    product_slug: Mapped[str] = mapped_column(String(160), index=True)
    quantity: Mapped[int] = mapped_column(Integer)
    variants: Mapped[dict] = mapped_column(JSON, default=dict)
    customization_mode: Mapped[str] = mapped_column(String(30), default="TEXT")

    inquiry: Mapped[BulkInquiry] = relationship(back_populates="items")


class ProductCollection(Base):
    __tablename__ = "product_collections"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    slug: Mapped[str] = mapped_column(String(140), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    kind: Mapped[str] = mapped_column(String(40), index=True)
    description: Mapped[str] = mapped_column(Text)
    image_url: Mapped[str | None] = mapped_column(String(300), nullable=True)
    product_slugs: Mapped[list[str]] = mapped_column(JSON, default=list)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class BulkSolution(Base):
    __tablename__ = "bulk_solutions"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    slug: Mapped[str] = mapped_column(String(140), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    audience: Mapped[str] = mapped_column(String(100), index=True)
    items: Mapped[list[dict]] = mapped_column(JSON, default=list)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class DesignRequest(Base):
    __tablename__ = "design_requests"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    reference: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    customer_name: Mapped[str] = mapped_column(String(140))
    customer_email: Mapped[str] = mapped_column(String(254), index=True)
    user_id: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    cart_item_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    order_item_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    bulk_inquiry_item_id: Mapped[str | None] = mapped_column(ForeignKey("bulk_inquiry_items.id", ondelete="SET NULL"), nullable=True)
    request_type: Mapped[str] = mapped_column(String(40), default="DESIGN_SERVICE")
    idea_description: Mapped[str] = mapped_column(Text)
    requested_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    style_preference: Mapped[str | None] = mapped_column(String(80), nullable=True)
    preferred_colors: Mapped[list[str]] = mapped_column(JSON, default=list)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    deadline: Mapped[str | None] = mapped_column(String(10), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="SUBMITTED", index=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_by: Mapped[str | None] = mapped_column(String(140), nullable=True)
    approved_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    product: Mapped[Product] = relationship()
    attachments: Mapped[list["DesignRequestAttachment"]] = relationship(back_populates="design_request", cascade="all, delete-orphan")
    versions: Mapped[list["DesignVersion"]] = relationship(back_populates="design_request", cascade="all, delete-orphan")
    messages: Mapped[list["DesignMessage"]] = relationship(back_populates="design_request", cascade="all, delete-orphan")


class DesignRequestAttachment(Base):
    __tablename__ = "design_request_attachments"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    design_request_id: Mapped[str] = mapped_column(ForeignKey("design_requests.id", ondelete="CASCADE"), index=True)
    file_key: Mapped[str] = mapped_column(String(400))
    file_type: Mapped[str] = mapped_column(String(80))
    original_filename: Mapped[str] = mapped_column(String(255))
    purpose: Mapped[str] = mapped_column(String(40), default="reference")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    design_request: Mapped[DesignRequest] = relationship(back_populates="attachments")


class DesignVersion(Base):
    __tablename__ = "design_versions"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    design_request_id: Mapped[str] = mapped_column(ForeignKey("design_requests.id", ondelete="CASCADE"), index=True)
    version_number: Mapped[int] = mapped_column(Integer)
    preview_file_key: Mapped[str] = mapped_column(String(400))
    production_file_key: Mapped[str | None] = mapped_column(String(400), nullable=True)
    designer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[str] = mapped_column(String(140))
    approval_state: Mapped[str] = mapped_column(String(30), default="PENDING")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    design_request: Mapped[DesignRequest] = relationship(back_populates="versions")


class DesignMessage(Base):
    __tablename__ = "design_messages"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    design_request_id: Mapped[str] = mapped_column(ForeignKey("design_requests.id", ondelete="CASCADE"), index=True)
    author_type: Mapped[str] = mapped_column(String(20))
    author_name: Mapped[str] = mapped_column(String(140))
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    design_request: Mapped[DesignRequest] = relationship(back_populates="messages")
