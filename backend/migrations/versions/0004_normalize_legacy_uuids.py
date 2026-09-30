"""Normalize UUIDs inserted by the legacy catalogue migration.

Revision ID: 0004_normalize_legacy_uuids
Revises: 0003_product_image_crop
"""

from alembic import op

revision = "0004_normalize_legacy_uuids"
down_revision = "0003_product_image_crop"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    for table in ("product_images", "bulk_price_tiers", "print_areas"):
        bind.exec_driver_sql(f"UPDATE {table} SET id = replace(id, '-', '') WHERE id LIKE '%-%'")


def downgrade() -> None:
    # Both representations describe the same UUID, so no data change is required.
    pass
