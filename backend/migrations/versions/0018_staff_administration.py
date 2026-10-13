"""Staff MFA profiles and invitations."""
import sqlalchemy as sa
from alembic import op

revision = "0018_staff_administration"
down_revision = "0017_customer_marketplace"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("staff_profiles",
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("permissions", sa.JSON(), nullable=False),
        sa.Column("mfa_ciphertext", sa.Text(), nullable=False),
        sa.Column("last_totp_counter", sa.Integer(), nullable=False),
        sa.Column("mfa_confirmed", sa.Boolean(), nullable=False))
    op.create_table("staff_invitations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("role", sa.String(30), nullable=False),
        sa.Column("permissions", sa.JSON(), nullable=False),
        sa.Column("token_digest", sa.String(64), nullable=False, unique=True),
        sa.Column("mfa_ciphertext", sa.Text(), nullable=False),
        sa.Column("invited_by", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_staff_invitations_email", "staff_invitations", ["email"])


def downgrade():
    op.drop_table("staff_invitations")
    op.drop_table("staff_profiles")
