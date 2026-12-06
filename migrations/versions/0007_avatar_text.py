"""Store uploaded profile photos in the avatar field."""
from alembic import op
import sqlalchemy as sa

revision = "0007_avatar_text"
down_revision = "0006_demo_features"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users") as batch:
        batch.alter_column("avatar_url", type_=sa.Text(), existing_type=sa.String(2048), existing_nullable=True)


def downgrade():
    with op.batch_alter_table("users") as batch:
        batch.alter_column("avatar_url", type_=sa.String(2048), existing_type=sa.Text(), existing_nullable=True)
