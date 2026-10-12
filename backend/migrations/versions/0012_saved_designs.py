"""saved designs and private artwork

Revision ID: 0012_saved_designs
Revises: 0011_print_area_dimensions
"""

import sqlalchemy as sa
from alembic import op

revision = "0012_saved_designs"
down_revision = "0011_print_area_dimensions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "saved_designs",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("customer_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_id", sa.Uuid(as_uuid=False), sa.ForeignKey("products.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("seller_id", sa.String(36), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("document", sa.JSON(), nullable=False),
        sa.Column("preview_key", sa.String(500), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(30), nullable=False, server_default="DRAFT"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    for column in ("customer_id", "product_id", "seller_id", "status"):
        op.create_index(f"ix_saved_designs_{column}", "saved_designs", [column])
    op.create_table(
        "artwork_assets",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("customer_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("design_id", sa.Uuid(as_uuid=False), sa.ForeignKey("saved_designs.id", ondelete="SET NULL"), nullable=True),
        sa.Column("storage_key", sa.String(500), nullable=False, unique=True),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("media_type", sa.String(80), nullable=False),
        sa.Column("byte_size", sa.Integer(), nullable=False),
        sa.Column("width", sa.Integer(), nullable=False),
        sa.Column("height", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_artwork_assets_customer_id", "artwork_assets", ["customer_id"])
    op.create_index("ix_artwork_assets_design_id", "artwork_assets", ["design_id"])


def downgrade() -> None:
    op.drop_table("artwork_assets")
    op.drop_table("saved_designs")
