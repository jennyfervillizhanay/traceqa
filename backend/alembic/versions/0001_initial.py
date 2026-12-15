"""Initial TraceQA schema. Frozen table definitions for reproducible migration."""

from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Schema snapshot is generated once and versioned, independent of future models.
    from app.migration_0001 import metadata

    metadata.create_all(op.get_bind())


def downgrade():
    from app.migration_0001 import metadata

    metadata.drop_all(op.get_bind())
