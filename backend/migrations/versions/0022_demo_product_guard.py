"""Persist the non-purchasable demo product marker."""

import sqlalchemy as sa
from alembic import op

revision = "0022_demo_product_guard"
down_revision = "0021_guest_support_tickets"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("products", sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    op.drop_column("products", "is_demo")
