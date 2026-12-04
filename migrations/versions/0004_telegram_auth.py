"""Add optional telegram_id to users."""
import sqlalchemy as sa
from alembic import op

revision = "0004_telegram_auth"
down_revision = "0003_sessions_limits"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("telegram_id", sa.BigInteger(), nullable=True))
    op.create_index("ix_users_telegram_id", "users", ["telegram_id"], unique=True)


def downgrade():
    op.drop_index("ix_users_telegram_id", table_name="users")
    with op.batch_alter_table("users") as batch:
        batch.drop_column("telegram_id")
