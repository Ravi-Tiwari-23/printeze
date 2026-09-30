"""Add product image crop metadata.

Revision ID: 0003_product_image_crop
Revises: e0b950e98d58
"""

import sqlalchemy as sa
from alembic import op

revision = "0003_product_image_crop"
down_revision = "e0b950e98d58"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "product_images",
        sa.Column("crop", sa.JSON(), server_default="{}", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("product_images", "crop")
