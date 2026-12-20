
import secrets
import uuid

import psycopg
from psycopg import sql
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.models.models import Business, Product, TenantDatabase
from app.models.tenant import Product as TenantProduct
from app.services.encryption import encrypt_secret
from app.services.tenant_migrations import upgrade_tenant_database


def provision_tenant_for_business(
    db: Session,
    business_id: str,
) -> TenantDatabase:
    """
    Create a dedicated tenant database, run migrations,
    copy existing products, and register encrypted credentials.
    """

    if not settings.tenant_admin_url:
        raise RuntimeError("TENANT_ADMIN_URL is not configured")

    business_uuid = uuid.UUID(business_id)
    business_id = str(business_uuid)

    business = db.get(Business, business_id)
    if business is None:
        raise ValueError("Business does not exist")

    existing = (
        db.query(TenantDatabase)
        .filter(TenantDatabase.business_id == business_id)
        .first()
    )
    if existing is not None:
        raise ValueError("A tenant database record already exists")

    # Read the existing central products before provisioning.
    source_products = (
        db.query(Product)
        .filter(Product.business_id == business_id)
        .all()
    )

    # Preserve the product data independently of later database operations.
    product_data = [
        {
            "id": p.id,
            "name": p.name,
            "description": p.description,
            "category": p.category,
            "price": p.price,
            "stock": p.stock,
            "status": p.status,
            "featured": p.featured,
            "image": p.image,
            "created_at": p.created_at,
        }
        for p in source_products
    ]

    uuid_hex = business_uuid.hex
    database_name = f"taventra_db_{uuid_hex}"
    database_username = f"taventra_t_{uuid_hex}"
    database_password = secrets.token_urlsafe(32)

    admin_url = make_url(settings.tenant_admin_url)

    connection_args = {
        "host": admin_url.host,
        "port": admin_url.port or 5432,
        "dbname": admin_url.database,
        "user": admin_url.username,
        "password": admin_url.password,
    }

    role_created = False
    database_created = False
    registry_saved = False

    try:
        # 1. Create the dedicated PostgreSQL login and database.
        with psycopg.connect(
            **connection_args,
            autocommit=True,
        ) as conn:

            role_exists = conn.execute(
                "SELECT 1 FROM pg_roles WHERE rolname = %s",
                (database_username,),
            ).fetchone()

            database_exists = conn.execute(
                "SELECT 1 FROM pg_database WHERE datname = %s",
                (database_name,),
            ).fetchone()

            if role_exists or database_exists:
                raise RuntimeError(
                    "A tenant database or login already exists. "
                    "Existing resources were not changed."
                )

            conn.execute(
                sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                    sql.Identifier(database_username),
                    sql.Literal(database_password),
                )
            )
            role_created = True

            conn.execute(
                sql.SQL("CREATE DATABASE {}").format(
                    sql.Identifier(database_name)
                )
            )
            database_created = True

            conn.execute(
                sql.SQL(
                    "GRANT ALL PRIVILEGES ON DATABASE {} TO {}"
                ).format(
                    sql.Identifier(database_name),
                    sql.Identifier(database_username),
                )
            )

        # Give the tenant login permission to create its tables.
        with psycopg.connect(
            **{
                **connection_args,
                "dbname": database_name,
            },
            autocommit=True,
        ) as conn:
            conn.execute(
                sql.SQL(
                    "GRANT USAGE, CREATE ON SCHEMA public TO {}"
                ).format(sql.Identifier(database_username))
            )

        tenant_url = admin_url.set(
            username=database_username,
            password=database_password,
            database=database_name,
        )

        tenant_engine = create_engine(
            tenant_url,
            pool_pre_ping=True,
        )

        try:
            # 2. Create tenant tables through Alembic migrations.
            upgrade_tenant_database(tenant_engine)

            # 3. Copy products while preserving their original IDs.
            TenantSession = sessionmaker(
                bind=tenant_engine,
                autoflush=False,
                autocommit=False,
            )

            with TenantSession() as tenant_db:
                for item in product_data:
                    tenant_product = TenantProduct(
                        id=item["id"],
                        name=item["name"],
                        description=item["description"],
                        category=item["category"],
                        price=item["price"],
                        stock=item["stock"],
                        status=item["status"],
                        featured=item["featured"],
                        image=item["image"],
                        created_at=item["created_at"],
                    )
                    tenant_db.add(tenant_product)

                tenant_db.commit()

                # Verify that every copied product is present.
                copied_count = (
                    tenant_db.query(TenantProduct).count()
                )

                if copied_count != len(product_data):
                    raise RuntimeError(
                        "Product migration verification failed"
                    )

        finally:
            tenant_engine.dispose()

        # 4 and 5. Save encrypted credentials and mark ready
        # only after migrations and product copying succeed.
        registry = TenantDatabase(
            business_id=business_id,
            database_name=database_name,
            database_username=database_username,
            encrypted_password=encrypt_secret(database_password),
            status="ready",
        )

        db.add(registry)
        db.commit()
        registry_saved = True

        return registry

    except Exception:
        db.rollback()

        # Remove only resources created by this attempt.
        if not registry_saved:
            try:
                with psycopg.connect(
                    **connection_args,
                    autocommit=True,
                ) as conn:

                    if database_created:
                        conn.execute(
                            sql.SQL(
                                "DROP DATABASE IF EXISTS {}"
                            ).format(sql.Identifier(database_name))
                        )

                    if role_created:
                        conn.execute(
                            sql.SQL(
                                "DROP ROLE IF EXISTS {}"
                            ).format(sql.Identifier(database_username))
                        )

            except Exception:
                pass

        raise
