"""notification deduplication

Revision ID: 0016_notification_dedupe
Revises: 0015_print_jobs
"""

import sqlalchemy as sa
from alembic import op

revision = "0016_notification_dedupe"
down_revision = "0015_print_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("notifications") as batch:
        batch.add_column(sa.Column("dedupe_key", sa.String(255), nullable=True))
        batch.create_unique_constraint("uq_notifications_dedupe_key", ["dedupe_key"])


def downgrade() -> None:
    with op.batch_alter_table("notifications") as batch:
        batch.drop_constraint("uq_notifications_dedupe_key", type_="unique")
        batch.drop_column("dedupe_key")
