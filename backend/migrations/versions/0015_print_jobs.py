"""payment events and print jobs

Revision ID: 0015_print_jobs
Revises: 0014_checkout_snapshots
"""

import sqlalchemy as sa
from alembic import op

revision = "0015_print_jobs"
down_revision = "0014_checkout_snapshots"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("payment_events",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True), sa.Column("provider_event_id", sa.String(160), nullable=False, unique=True),
        sa.Column("payment_intent_id", sa.String(120), nullable=False), sa.Column("event_type", sa.String(60), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False), sa.Column("processed_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_payment_events_provider_event_id", "payment_events", ["provider_event_id"], unique=True)
    op.create_index("ix_payment_events_payment_intent_id", "payment_events", ["payment_intent_id"])
    op.create_table("print_jobs",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True), sa.Column("order_id", sa.Uuid(as_uuid=False), sa.ForeignKey("orders.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("order_item_id", sa.Uuid(as_uuid=False), sa.ForeignKey("order_items.id", ondelete="RESTRICT"), nullable=False, unique=True),
        sa.Column("seller_id", sa.String(36), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("product_id", sa.Uuid(as_uuid=False), sa.ForeignKey("products.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("variant_id", sa.Uuid(as_uuid=False), sa.ForeignKey("product_variants.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("saved_design_id", sa.Uuid(as_uuid=False), sa.ForeignKey("saved_designs.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("status", sa.String(40), nullable=False, server_default="NEW"), sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("product_snapshot", sa.JSON(), nullable=False), sa.Column("pricing_snapshot", sa.JSON(), nullable=False),
        sa.Column("design_snapshot", sa.JSON(), nullable=False), sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()), sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    for column in ("order_id", "seller_id", "product_id", "status"):
        op.create_index(f"ix_print_jobs_{column}", "print_jobs", [column])
    op.create_table("print_job_events",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True), sa.Column("print_job_id", sa.Uuid(as_uuid=False), sa.ForeignKey("print_jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("from_status", sa.String(40), nullable=True), sa.Column("to_status", sa.String(40), nullable=False),
        sa.Column("actor_type", sa.String(30), nullable=False), sa.Column("actor_id", sa.String(100), nullable=True),
        sa.Column("note", sa.Text(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_print_job_events_print_job_id", "print_job_events", ["print_job_id"])
    op.create_table("production_assets",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True), sa.Column("print_job_id", sa.Uuid(as_uuid=False), sa.ForeignKey("print_jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("view", sa.String(60), nullable=False), sa.Column("kind", sa.String(30), nullable=False),
        sa.Column("storage_key", sa.String(500), nullable=False, unique=True), sa.Column("width_px", sa.Integer(), nullable=True),
        sa.Column("height_px", sa.Integer(), nullable=True), sa.Column("dpi", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("print_job_id", "view", "kind", name="uq_production_asset_view_kind"))
    op.create_index("ix_production_assets_print_job_id", "production_assets", ["print_job_id"])


def downgrade() -> None:
    op.drop_table("production_assets"); op.drop_table("print_job_events"); op.drop_table("print_jobs"); op.drop_table("payment_events")
