"""seller category membership, notifications and audit events

Revision ID: 0008_seller_categories
Revises: 0007_verification_email_outbox
"""

import sqlalchemy as sa
from alembic import op

revision = "0008_seller_categories"
down_revision = "0007_verification_email_outbox"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("seller_categories",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("seller_id", sa.String(36), sa.ForeignKey("seller_profiles.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("category_id", sa.Uuid(as_uuid=False), sa.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="REQUESTED"),
        sa.Column("requested_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("seller_id", "category_id", name="uq_seller_category"))
    op.create_index("ix_seller_categories_seller_id", "seller_categories", ["seller_id"])
    op.create_index("ix_seller_categories_category_id", "seller_categories", ["category_id"])
    op.create_index("ix_seller_categories_status", "seller_categories", ["status"])
    op.create_table("notifications",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
        sa.Column("audience", sa.String(30), nullable=False), sa.Column("kind", sa.String(80), nullable=False),
        sa.Column("title", sa.String(250), nullable=False), sa.Column("body", sa.Text(), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False), sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
    op.create_index("ix_notifications_audience", "notifications", ["audience"])
    op.create_index("ix_notifications_kind", "notifications", ["kind"])
    op.create_table("audit_events",
        sa.Column("id", sa.String(36), primary_key=True), sa.Column("actor_type", sa.String(30), nullable=False),
        sa.Column("actor_id", sa.String(100), nullable=True), sa.Column("action", sa.String(100), nullable=False),
        sa.Column("subject_type", sa.String(60), nullable=False), sa.Column("subject_id", sa.String(100), nullable=False),
        sa.Column("details", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_audit_events_action", "audit_events", ["action"])
    op.create_index("ix_audit_events_subject_id", "audit_events", ["subject_id"])


def downgrade() -> None:
    op.drop_table("audit_events")
    op.drop_table("notifications")
    op.drop_table("seller_categories")
