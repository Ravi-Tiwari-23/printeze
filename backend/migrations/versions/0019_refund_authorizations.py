"""Persist refund requests and authorization independently of payment settlement."""
import sqlalchemy as sa
from alembic import op

revision = "0019_refund_authorizations"
down_revision = "0018_staff_administration"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("staff_sessions",
        sa.Column("session_id",sa.String(36),sa.ForeignKey("auth_sessions.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("verified_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False))
    op.create_table("refund_authorizations",
        sa.Column("id",sa.String(36),primary_key=True),
        sa.Column("order_id",sa.Uuid(as_uuid=False),sa.ForeignKey("orders.id"),unique=True,nullable=False),
        sa.Column("amount",sa.Numeric(12,2),nullable=False),
        sa.Column("reason",sa.Text(),nullable=False),
        sa.Column("status",sa.String(30),nullable=False),
        sa.Column("requested_by",sa.String(36),sa.ForeignKey("users.id"),nullable=False),
        sa.Column("authorized_by",sa.String(36),sa.ForeignKey("users.id")),
        sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False))


def downgrade():
    op.drop_table("refund_authorizations")
    op.drop_table("staff_sessions")
