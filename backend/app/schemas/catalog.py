from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class OptionGroup(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    values: list[str] = Field(min_length=1, max_length=20)


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category_id: str
    category_slug: str
    seller: dict | None = None
    is_demo: bool = False
    sku: str | None = None
    short_description: str = ""
    compare_at_price: Decimal | None = None
    status: str = "active"
    active: bool = True
    allow_single_order: bool = True
    gift_suitable: bool = True
    business_suitable: bool = True
    track_inventory: bool = False
    minimum_quantity: int = 1
    specifications: dict = Field(default_factory=dict)
    variants: list[dict] = Field(default_factory=list)
    mockups: list[dict] = Field(default_factory=list)
    print_areas: list[dict] = Field(default_factory=list)
    slug: str
    name: str
    description: str
    starting_price: Decimal
    category_name: str
    customizable: bool
    bulk_available: bool
    featured: bool
    preview_kind: str
    options: list[OptionGroup]
    media: list[dict] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    collections: list[str] = Field(default_factory=list)
    customization_config: dict = Field(default_factory=dict)
    price_tiers: list[dict] = Field(default_factory=list)
    gift_options: dict = Field(default_factory=dict)
    quote_threshold: int = 500


class ProductList(BaseModel):
    items: list[ProductRead]
    total: int
    page: int = 1
    page_size: int = 24


class PriceEstimate(BaseModel):
    product_slug: str
    quantity: int
    unit_price: Decimal | None
    total: Decimal | None
    regular_total: Decimal
    savings: Decimal
    requires_quote: bool
    tier_label: str
    customization_charge: Decimal = Decimal(0)
    base_unit_price: Decimal = Decimal(0)


class CollectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str
    kind: str
    description: str
    image_url: str | None
    product_slugs: list[str]


class BulkSolutionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str
    description: str
    audience: str
    items: list[dict]
