"""Track successful notification channels across retries."""
from alembic import op
import sqlalchemy as sa

revision = "0004_notification_channels"
down_revision = "0003_gift_pools"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("notifications", sa.Column("telegram_sent_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("notifications", sa.Column("email_sent_at", sa.DateTime(timezone=True), nullable=True))


def downgrade():
    op.drop_column("notifications", "email_sent_at")
    op.drop_column("notifications", "telegram_sent_at")
