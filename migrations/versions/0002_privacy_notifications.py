"""Anonymized accounts and durable notification outbox."""
import sqlalchemy as sa
from alembic import op

revision = "0002_privacy_notifications"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users") as batch:
        batch.alter_column("email", existing_type=sa.String(320), nullable=True)
        batch.alter_column("password_hash", existing_type=sa.String(512), nullable=True)
        batch.add_column(sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("group_id", sa.Integer(), sa.ForeignKey("groups.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("event_key", sa.String(100), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.String(300)),
        sa.UniqueConstraint("event_key", "user_id"),
    )
    for column in ("user_id", "group_id", "available_at"):
        op.create_index(f"ix_notifications_{column}", "notifications", [column])


def downgrade():
    connection = op.get_bind()
    blocked = connection.execute(
        sa.text("SELECT COUNT(*) FROM users WHERE is_deleted = :deleted OR email IS NULL OR password_hash IS NULL"),
        {"deleted": True},
    ).scalar()
    if blocked:
        raise RuntimeError("Cannot downgrade with deleted or Telegram-only accounts; restore a backup instead")
    op.drop_table("notifications")
    with op.batch_alter_table("users") as batch:
        batch.drop_column("is_deleted")
        batch.alter_column("password_hash", existing_type=sa.String(512), nullable=False)
        batch.alter_column("email", existing_type=sa.String(320), nullable=False)
