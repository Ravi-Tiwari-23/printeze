"""Initial standalone product catalogue.

Revision ID: 0001_catalog
Revises:
Create Date: 2026-09-30
"""
import sqlalchemy as sa
from alembic import op

revision = "0001_catalog"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("slug", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("name"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_categories_name", "categories", ["name"])
    op.create_index("ix_categories_slug", "categories", ["slug"])
    op.create_table(
        "products",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("category_id", sa.Uuid(as_uuid=False), sa.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("slug", sa.String(160), nullable=False),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("starting_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("preview_kind", sa.String(30), nullable=False),
        sa.Column("options", sa.JSON(), nullable=False),
        sa.Column("customizable", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("bulk_available", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("featured", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index("ix_products_category_id", "products", ["category_id"])
    op.create_index("ix_products_slug", "products", ["slug"])
    op.create_index("ix_products_name", "products", ["name"])
    op.create_table(
        "bulk_inquiries",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("customer_name", sa.String(140), nullable=False),
        sa.Column("organization_name", sa.String(180), nullable=False),
        sa.Column("organization_type", sa.String(80), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("mobile", sa.String(20), nullable=False),
        sa.Column("product_slug", sa.String(160), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("required_date", sa.String(10), nullable=True),
        sa.Column("delivery_location", sa.String(240), nullable=False),
        sa.Column("requirements", sa.Text(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="new"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_bulk_inquiries_email", "bulk_inquiries", ["email"])
    op.create_index("ix_bulk_inquiries_product_slug", "bulk_inquiries", ["product_slug"])
    op.create_index("ix_bulk_inquiries_status", "bulk_inquiries", ["status"])


def downgrade() -> None:
    op.drop_table("bulk_inquiries")
    op.drop_table("products")
    op.drop_table("categories")
