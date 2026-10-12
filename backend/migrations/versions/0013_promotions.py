"""seller promotions

Revision ID: 0013_promotions
Revises: 0012_saved_designs
"""

import sqlalchemy as sa
from alembic import op

revision = "0013_promotions"
down_revision = "0012_saved_designs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "promotions",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("seller_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_id", sa.Uuid(as_uuid=False), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=True),
        sa.Column("name", sa.String(160), nullable=False), sa.Column("code", sa.String(60), nullable=True),
        sa.Column("discount_type", sa.String(20), nullable=False), sa.Column("value", sa.Numeric(12, 2), nullable=False),
        sa.Column("min_quantity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True), sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("stackable", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="0"),
    )
    for column in ("seller_id", "product_id", "code"):
        op.create_index(f"ix_promotions_{column}", "promotions", [column])


def downgrade() -> None:
    op.drop_table("promotions")
