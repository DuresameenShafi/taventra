
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import Engine

from app.core.config import settings


def upgrade_tenant_database(engine: Engine) -> None:
    """
    Apply tenant database migrations using an existing,
    trusted connection to that tenant database.
    """

    alembic_config = Config("tenant_alembic.ini")

    with engine.connect() as connection:
        alembic_config.attributes["connection"] = connection
        command.upgrade(alembic_config, "head")
