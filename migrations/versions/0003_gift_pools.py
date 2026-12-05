"""Private gift pools and self-reported contributions."""
from alembic import op
import sqlalchemy as sa

revision = "0003_gift_pools"
down_revision = "0002_language_interests"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "gift_pools",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("group_id", sa.Integer(), sa.ForeignKey("groups.id", ondelete="CASCADE"), nullable=False),
        sa.Column("assignment_id", sa.Integer(), sa.ForeignKey("assignments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("creator_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("target_amount", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_gift_pools_group_id", "gift_pools", ["group_id"])
    op.create_index("ix_gift_pools_assignment_id", "gift_pools", ["assignment_id"])
    op.create_table(
        "pool_contributions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("pool_id", sa.Integer(), sa.ForeignKey("gift_pools.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("paid", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("pool_id", "user_id"),
    )
    op.create_index("ix_pool_contributions_pool_id", "pool_contributions", ["pool_id"])

def downgrade():
    op.drop_table("pool_contributions")
    op.drop_table("gift_pools")
