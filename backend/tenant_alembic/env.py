from logging.config import fileConfig

from alembic import context

from app.db.tenant_base import TenantBase
from app.models import tenant  # noqa: F401


config = context.config

if config.config_file_name:
    fileConfig(config.config_file_name)

target_metadata = TenantBase.metadata


def run_migrations_online():
    connection = config.attributes.get("connection")

    if connection is None:
        raise RuntimeError(
            "A tenant database connection must be supplied "
            "by the tenant migration runner."
        )

    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    raise RuntimeError(
        "Offline tenant migrations are not supported."
    )
else:
    run_migrations_online()

   