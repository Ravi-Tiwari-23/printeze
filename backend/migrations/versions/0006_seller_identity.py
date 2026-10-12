"""seller identity

Revision ID: 0006_seller_identity
Revises: 0005_customer_identity
"""

import sqlalchemy as sa
from alembic import op

revision = "0006_seller_identity"
down_revision = "0005_customer_identity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "seller_profiles",
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("owner_name", sa.String(length=160), nullable=False),
        sa.Column("mobile", sa.String(length=30), nullable=False),
        sa.Column("shop_name", sa.String(length=180), nullable=False),
        sa.Column("shop_description", sa.Text(), nullable=False),
        sa.Column("shop_address", sa.Text(), nullable=False),
        sa.Column("city", sa.String(length=100), nullable=False),
        sa.Column("state", sa.String(length=100), nullable=False),
        sa.Column("pin_code", sa.String(length=10), nullable=False),
        sa.Column("shop_logo_url", sa.String(length=1000), nullable=True),
        sa.Column("years_experience", sa.String(length=30), nullable=False),
        sa.Column("business_type", sa.String(length=100), nullable=False),
        sa.Column("gstin", sa.String(length=15), nullable=True),
        sa.Column("gst_registered", sa.Boolean(), nullable=True),
        sa.Column("requested_category_slugs", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="PENDING_EMAIL_VERIFICATION"),
    )
    op.create_index("ix_seller_profiles_shop_name", "seller_profiles", ["shop_name"], unique=True)
    op.create_index("ix_seller_profiles_status", "seller_profiles", ["status"])


def downgrade() -> None:
    op.drop_table("seller_profiles")
