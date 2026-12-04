"""user language and member interests"""
import sqlalchemy as sa
from alembic import op

revision = "0002_language_interests"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("language", sa.String(2), nullable=False, server_default="ru"))
    with op.batch_alter_table("members") as batch:
        batch.add_column(sa.Column("interests", sa.String(500)))


def downgrade():
    with op.batch_alter_table("members") as batch:
        batch.drop_column("interests")
    with op.batch_alter_table("users") as batch:
        batch.drop_column("language")
