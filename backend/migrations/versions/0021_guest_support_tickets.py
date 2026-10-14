"""Private guest support tickets and messages."""
from alembic import op

from app.models.support import GuestSupportMessage, GuestSupportTicket

revision = "0021_guest_support_tickets"
down_revision = "0020_support"
branch_labels = None
depends_on = None


def upgrade():
    GuestSupportTicket.__table__.create(op.get_bind())
    GuestSupportMessage.__table__.create(op.get_bind())


def downgrade():
    GuestSupportMessage.__table__.drop(op.get_bind())
    GuestSupportTicket.__table__.drop(op.get_bind())
