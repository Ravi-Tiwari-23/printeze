"""seller-owned product lifecycle

Revision ID: 0009_seller_products
Revises: 0008_seller_categories
"""

import sqlalchemy as sa
from alembic import op

revision = "0009_seller_products"
down_revision = "0008_seller_categories"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("products") as batch:
        batch.add_column(sa.Column("seller_id", sa.String(36), nullable=True))
        batch.create_foreign_key("fk_products_seller_id", "users", ["seller_id"], ["id"], ondelete="RESTRICT")
        batch.create_index("ix_products_seller_id", ["seller_id"])


def downgrade() -> None:
    with op.batch_alter_table("products") as batch:
        batch.drop_index("ix_products_seller_id")
        batch.drop_constraint("fk_products_seller_id", type_="foreignkey")
        batch.drop_column("seller_id")
