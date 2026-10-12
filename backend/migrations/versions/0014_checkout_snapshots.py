"""checkout ownership and snapshots

Revision ID: 0014_checkout_snapshots
Revises: 0013_promotions
"""

import sqlalchemy as sa
from alembic import op

revision = "0014_checkout_snapshots"
down_revision = "0013_promotions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("carts") as batch:
        batch.add_column(sa.Column("customer_id", sa.String(36), nullable=True))
        batch.create_foreign_key("fk_carts_customer_id", "users", ["customer_id"], ["id"], ondelete="SET NULL")
        batch.create_index("ix_carts_customer_id", ["customer_id"])
    with op.batch_alter_table("cart_items") as batch:
        batch.add_column(sa.Column("saved_design_id", sa.Uuid(as_uuid=False), nullable=True))
        batch.add_column(sa.Column("pricing_snapshot", sa.JSON(), nullable=False, server_default="{}"))
        batch.create_foreign_key("fk_cart_items_saved_design_id", "saved_designs", ["saved_design_id"], ["id"], ondelete="RESTRICT")
    with op.batch_alter_table("orders") as batch:
        batch.add_column(sa.Column("customer_id", sa.String(36), nullable=True))
        batch.add_column(sa.Column("payment_provider", sa.String(30), nullable=True))
        batch.add_column(sa.Column("payment_intent_id", sa.String(120), nullable=True))
        batch.add_column(sa.Column("payment_status", sa.String(30), nullable=False, server_default="NOT_STARTED"))
        batch.create_foreign_key("fk_orders_customer_id", "users", ["customer_id"], ["id"], ondelete="RESTRICT")
        batch.create_index("ix_orders_customer_id", ["customer_id"])
        batch.create_unique_constraint("uq_orders_payment_intent_id", ["payment_intent_id"])
    with op.batch_alter_table("order_items") as batch:
        batch.add_column(sa.Column("seller_id", sa.String(36), nullable=True))
        batch.add_column(sa.Column("saved_design_id", sa.Uuid(as_uuid=False), nullable=True))
        batch.add_column(sa.Column("pricing_snapshot", sa.JSON(), nullable=False, server_default="{}"))
        batch.create_foreign_key("fk_order_items_seller_id", "users", ["seller_id"], ["id"], ondelete="RESTRICT")
        batch.create_foreign_key("fk_order_items_saved_design_id", "saved_designs", ["saved_design_id"], ["id"], ondelete="RESTRICT")
        batch.create_index("ix_order_items_seller_id", ["seller_id"])


def downgrade() -> None:
    with op.batch_alter_table("order_items") as batch:
        batch.drop_index("ix_order_items_seller_id")
        batch.drop_constraint("fk_order_items_saved_design_id", type_="foreignkey")
        batch.drop_constraint("fk_order_items_seller_id", type_="foreignkey")
        batch.drop_column("pricing_snapshot"); batch.drop_column("saved_design_id"); batch.drop_column("seller_id")
    with op.batch_alter_table("orders") as batch:
        batch.drop_constraint("uq_orders_payment_intent_id", type_="unique")
        batch.drop_index("ix_orders_customer_id"); batch.drop_constraint("fk_orders_customer_id", type_="foreignkey")
        batch.drop_column("payment_status"); batch.drop_column("payment_intent_id"); batch.drop_column("payment_provider"); batch.drop_column("customer_id")
    with op.batch_alter_table("cart_items") as batch:
        batch.drop_constraint("fk_cart_items_saved_design_id", type_="foreignkey")
        batch.drop_column("pricing_snapshot"); batch.drop_column("saved_design_id")
    with op.batch_alter_table("carts") as batch:
        batch.drop_index("ix_carts_customer_id"); batch.drop_constraint("fk_carts_customer_id", type_="foreignkey"); batch.drop_column("customer_id")
