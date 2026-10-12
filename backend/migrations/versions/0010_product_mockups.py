"""product mockups

Revision ID: 0010_product_mockups
Revises: 0009_seller_products
"""

import sqlalchemy as sa
from alembic import op

revision = "0010_product_mockups"
down_revision = "0009_seller_products"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "product_mockups",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("product_id", sa.Uuid(as_uuid=False), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("variant_id", sa.Uuid(as_uuid=False), sa.ForeignKey("product_variants.id", ondelete="SET NULL"), nullable=True),
        sa.Column("view", sa.String(60), nullable=False),
        sa.Column("colour", sa.String(80), nullable=False, server_default=""),
        sa.Column("image_url", sa.String(1000), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.UniqueConstraint("product_id", "view", "colour", "variant_id", name="uq_product_mockup_view"),
    )
    op.create_index("ix_product_mockups_product_id", "product_mockups", ["product_id"])
    op.create_index("ix_product_mockups_variant_id", "product_mockups", ["variant_id"])


def downgrade() -> None:
    op.drop_table("product_mockups")
