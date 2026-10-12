"""print area geometry and templates

Revision ID: 0011_print_area_dimensions
Revises: 0010_product_mockups
"""

import sqlalchemy as sa
from alembic import op

revision = "0011_print_area_dimensions"
down_revision = "0010_product_mockups"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("print_areas") as batch:
        batch.add_column(sa.Column("view", sa.String(60), nullable=False, server_default="Front"))
        batch.add_column(sa.Column("physical_width", sa.Numeric(10, 3), nullable=False, server_default="100"))
        batch.add_column(sa.Column("physical_height", sa.Numeric(10, 3), nullable=False, server_default="100"))
        batch.add_column(sa.Column("unit", sa.String(10), nullable=False, server_default="mm"))
        batch.add_column(sa.Column("target_dpi", sa.Integer(), nullable=False, server_default="300"))
        batch.add_column(sa.Column("bleed", sa.Numeric(10, 3), nullable=False, server_default="0"))
        batch.add_column(sa.Column("safe_margin", sa.Numeric(10, 3), nullable=False, server_default="0"))
        batch.create_unique_constraint("uq_print_area_view_code", ["product_id", "view", "code"])
    op.create_table(
        "print_area_templates",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("category_id", sa.Uuid(as_uuid=False), sa.ForeignKey("categories.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("areas", sa.JSON(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_print_area_templates_category_id", "print_area_templates", ["category_id"])


def downgrade() -> None:
    op.drop_table("print_area_templates")
    with op.batch_alter_table("print_areas") as batch:
        batch.drop_constraint("uq_print_area_view_code", type_="unique")
        for column in ("safe_margin", "bleed", "target_dpi", "unit", "physical_height", "physical_width", "view"):
            batch.drop_column(column)
