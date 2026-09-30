from datetime import date

from pydantic import BaseModel, EmailStr, Field, model_validator


class QuoteItem(BaseModel):
    product_slug: str = Field(min_length=2, max_length=160)
    quantity: int = Field(ge=25, le=1_000_000)
    variants: dict[str, str] = Field(default_factory=dict)
    customization_mode: str = Field(default="TEXT", max_length=30)


class QuoteRequest(BaseModel):
    customer_name: str = Field(min_length=2, max_length=140)
    organization_name: str = Field(min_length=2, max_length=180)
    organization_type: str = Field(min_length=2, max_length=80)
    email: EmailStr
    mobile: str = Field(pattern=r"^[+0-9 ()-]{8,20}$")
    product_slug: str | None = Field(default=None, min_length=2, max_length=160)
    quantity: int | None = Field(default=None, ge=25, le=1_000_000)
    items: list[QuoteItem] = Field(default_factory=list, max_length=20)
    required_date: date | None = None
    delivery_location: str = Field(min_length=3, max_length=240)
    requirements: str = Field(min_length=10, max_length=5000)

    @model_validator(mode="after")
    def require_items_or_legacy_product(self):
        if self.items:
            return self
        if self.product_slug and self.quantity:
            self.items = [QuoteItem(product_slug=self.product_slug, quantity=self.quantity)]
            return self
        raise ValueError("Add at least one product and quantity.")


class QuoteCreated(BaseModel):
    id: str
    status: str
    message: str
