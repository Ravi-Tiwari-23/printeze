"""Add commerce configuration, collections, bulk items and design requests.

Revision ID: 0002_commerce_design
Revises: 0001_catalog
Create Date: 2026-09-30
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_commerce_design"
down_revision = "0001_catalog"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("products", sa.Column("media", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("products", sa.Column("tags", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("products", sa.Column("collections", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("products", sa.Column("customization_config", sa.JSON(), nullable=False, server_default="{}"))
    op.add_column("products", sa.Column("price_tiers", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("products", sa.Column("gift_options", sa.JSON(), nullable=False, server_default="{}"))
    op.add_column("products", sa.Column("quote_threshold", sa.Integer(), nullable=False, server_default="500"))

    op.create_table(
        "bulk_inquiry_items",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("inquiry_id", sa.Uuid(as_uuid=False), sa.ForeignKey("bulk_inquiries.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_slug", sa.String(160), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("variants", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("customization_mode", sa.String(30), nullable=False, server_default="TEXT"),
    )
    op.create_index("ix_bulk_inquiry_items_inquiry_id", "bulk_inquiry_items", ["inquiry_id"])
    op.create_index("ix_bulk_inquiry_items_product_slug", "bulk_inquiry_items", ["product_slug"])

    op.create_table(
        "product_collections",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("slug", sa.String(140), nullable=False, unique=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("kind", sa.String(40), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("image_url", sa.String(300), nullable=True),
        sa.Column("product_slugs", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index("ix_product_collections_slug", "product_collections", ["slug"])
    op.create_index("ix_product_collections_kind", "product_collections", ["kind"])

    op.create_table(
        "bulk_solutions",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("slug", sa.String(140), nullable=False, unique=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("audience", sa.String(100), nullable=False),
        sa.Column("items", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index("ix_bulk_solutions_slug", "bulk_solutions", ["slug"])
    op.create_index("ix_bulk_solutions_audience", "bulk_solutions", ["audience"])

    op.create_table(
        "design_requests",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("reference", sa.String(24), nullable=False, unique=True),
        sa.Column("product_id", sa.Uuid(as_uuid=False), sa.ForeignKey("products.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("customer_name", sa.String(140), nullable=False),
        sa.Column("customer_email", sa.String(254), nullable=False),
        sa.Column("user_id", sa.String(80), nullable=True),
        sa.Column("cart_item_id", sa.String(80), nullable=True),
        sa.Column("order_item_id", sa.String(80), nullable=True),
        sa.Column("bulk_inquiry_item_id", sa.Uuid(as_uuid=False), sa.ForeignKey("bulk_inquiry_items.id", ondelete="SET NULL"), nullable=True),
        sa.Column("request_type", sa.String(40), nullable=False, server_default="DESIGN_SERVICE"),
        sa.Column("idea_description", sa.Text(), nullable=False),
        sa.Column("requested_text", sa.Text(), nullable=True),
        sa.Column("style_preference", sa.String(80), nullable=True),
        sa.Column("preferred_colors", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("details", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("deadline", sa.String(10), nullable=True),
        sa.Column("status", sa.String(40), nullable=False, server_default="SUBMITTED"),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_by", sa.String(140), nullable=True),
        sa.Column("approved_version", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    for name, cols in (
        ("ix_design_requests_reference", ["reference"]), ("ix_design_requests_product_id", ["product_id"]),
        ("ix_design_requests_customer_email", ["customer_email"]), ("ix_design_requests_user_id", ["user_id"]),
        ("ix_design_requests_status", ["status"]),
    ):
        op.create_index(name, "design_requests", cols)

    op.create_table(
        "design_request_attachments",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("design_request_id", sa.Uuid(as_uuid=False), sa.ForeignKey("design_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_key", sa.String(400), nullable=False),
        sa.Column("file_type", sa.String(80), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("purpose", sa.String(40), nullable=False, server_default="reference"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_design_request_attachments_design_request_id", "design_request_attachments", ["design_request_id"])

    op.create_table(
        "design_versions",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("design_request_id", sa.Uuid(as_uuid=False), sa.ForeignKey("design_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("preview_file_key", sa.String(400), nullable=False),
        sa.Column("production_file_key", sa.String(400), nullable=True),
        sa.Column("designer_notes", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(140), nullable=False),
        sa.Column("approval_state", sa.String(30), nullable=False, server_default="PENDING"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_design_versions_design_request_id", "design_versions", ["design_request_id"])

    op.create_table(
        "design_messages",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("design_request_id", sa.Uuid(as_uuid=False), sa.ForeignKey("design_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("author_type", sa.String(20), nullable=False),
        sa.Column("author_name", sa.String(140), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_design_messages_design_request_id", "design_messages", ["design_request_id"])


def downgrade() -> None:
    op.drop_table("design_messages")
    op.drop_table("design_versions")
    op.drop_table("design_request_attachments")
    op.drop_table("design_requests")
    op.drop_table("bulk_solutions")
    op.drop_table("product_collections")
    op.drop_table("bulk_inquiry_items")
    for column in ("quote_threshold", "gift_options", "price_tiers", "customization_config", "collections", "tags", "media"):
        op.drop_column("products", column)
