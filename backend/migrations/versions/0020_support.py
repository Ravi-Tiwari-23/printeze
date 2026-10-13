"""Persistent support conversations, private messages and staff presence."""
from alembic import op

from app.models.support import (
    SupportAgent,
    SupportAttachment,
    SupportConversation,
    SupportMessage,
    SupportReply,
)

revision = "0020_support"
down_revision = "0019_refund_authorizations"
branch_labels = None
depends_on = None


def upgrade():
    for model in (SupportConversation, SupportAttachment, SupportMessage, SupportAgent, SupportReply):
        model.__table__.create(op.get_bind())


def downgrade():
    for model in (SupportReply, SupportAgent, SupportMessage, SupportAttachment, SupportConversation):
        model.__table__.drop(op.get_bind())
