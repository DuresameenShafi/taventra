"""Initial central database baseline."""

from alembic import op

from app.db.session import Base
from app import models  # Register all central models


revision = "f9ec97f8bd2e"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    Base.metadata.create_all(bind=op.get_bind())


def downgrade():
    # Intentionally non-destructive.
    # Never automatically drop production data.
    pass