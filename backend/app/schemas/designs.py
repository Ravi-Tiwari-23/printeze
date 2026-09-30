from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

DesignStatus = Literal[
    "SUBMITTED", "UNDER_REVIEW", "DESIGNER_ASSIGNED", "DESIGN_IN_PROGRESS", "PROOF_READY",
    "CUSTOMER_CHANGES_REQUESTED", "REVISION_IN_PROGRESS", "CUSTOMER_APPROVED", "REJECTED", "CANCELLED",
]


class DesignRequestCreate(BaseModel):
    product_slug: str
    customer_name: str = Field(min_length=2, max_length=140)
    customer_email: EmailStr
    idea_description: str = Field(min_length=10, max_length=5000)
    requested_text: str | None = Field(default=None, max_length=1000)
    style_preference: str | None = Field(default=None, max_length=80)
    preferred_colors: list[str] = Field(default_factory=list, max_length=12)
    details: dict = Field(default_factory=dict)
    quantity: int = Field(default=1, ge=1, le=1_000_000)
    deadline: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    cart_item_id: str | None = None


class DesignMessageCreate(BaseModel):
    author_type: Literal["CUSTOMER", "DESIGNER", "ADMIN"] = "CUSTOMER"
    author_name: str = Field(min_length=2, max_length=140)
    message: str = Field(min_length=2, max_length=3000)


class DesignApproval(BaseModel):
    customer_name: str = Field(min_length=2, max_length=140)
    version_number: int = Field(ge=1)


class DesignRequestCreated(BaseModel):
    id: str
    reference: str
    status: DesignStatus
    message: str


class DesignRequestRead(BaseModel):
    id: str
    reference: str
    product_slug: str
    product_name: str
    customer_name: str
    customer_email: str
    idea_description: str
    requested_text: str | None
    style_preference: str | None
    preferred_colors: list[str]
    details: dict
    quantity: int
    deadline: str | None
    status: str
    approved_at: datetime | None
    approved_version: int | None
    attachments: list[dict]
    versions: list[dict]
    messages: list[dict]
    created_at: datetime
