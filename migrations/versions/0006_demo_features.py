"""Persist group details, delivery details and notification preferences."""
from alembic import op
import sqlalchemy as sa

revision = "0006_demo_features"
down_revision = "0005_rate_limits"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("groups", sa.Column("description", sa.Text(), nullable=False, server_default=""))
    op.add_column("users", sa.Column("notification_preferences", sa.JSON(), nullable=False, server_default="{}"))
    op.create_table(
        "delivery_addresses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("group_id", sa.Integer(), sa.ForeignKey("groups.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("city", sa.String(150), nullable=False),
        sa.Column("point", sa.String(500), nullable=False),
        sa.Column("phone", sa.String(50), nullable=False),
        sa.Column("comment", sa.String(1000), nullable=False),
        sa.UniqueConstraint("group_id", "user_id"),
    )
    op.create_index("ix_delivery_addresses_group_id", "delivery_addresses", ["group_id"])
    op.create_table(
        "telegram_link_codes",
        sa.Column("digest", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("expires_at", sa.Float(), nullable=False),
    )
    op.create_index("ix_telegram_link_codes_user_id", "telegram_link_codes", ["user_id"])
    op.create_index("ix_telegram_link_codes_expires_at", "telegram_link_codes", ["expires_at"])


def downgrade():
    op.drop_index("ix_telegram_link_codes_expires_at", table_name="telegram_link_codes")
    op.drop_index("ix_telegram_link_codes_user_id", table_name="telegram_link_codes")
    op.drop_table("telegram_link_codes")
    op.drop_index("ix_delivery_addresses_group_id", table_name="delivery_addresses")
    op.drop_table("delivery_addresses")
    with op.batch_alter_table("users") as batch:
        batch.drop_column("notification_preferences")
    with op.batch_alter_table("groups") as batch:
        batch.drop_column("description")
