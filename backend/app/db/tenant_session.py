
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

def create_tenant_session(database_url: str):
    """
    Create a database session factory for one store.
    The database URL must come from the trusted central
    tenant registry, never directly from a frontend request.
    """
    engine = create_engine(
        database_url,
        pool_pre_ping=True,
    )

    TenantSession = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    return engine, TenantSession
