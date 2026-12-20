
import jwt

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.db.tenant_session import create_tenant_session
from app.models import User, Business, TenantDatabase
from app.services.encryption import decrypt_secret


bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if not credentials:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.secret_key,
            algorithms=["HS256"],
        )
        user_id = payload.get("sub")

    except jwt.PyJWTError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
        )

    user = db.get(User, user_id) if user_id else None

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found",
        )

    return user


def owned_business(
    business_id: str,
    user: User,
    db: Session,
) -> Business:
    business = (
        db.query(Business)
        .filter(
            Business.id == business_id,
            Business.owner_id == user.id,
        )
        .first()
    )

    if not business:
        raise HTTPException(
            status_code=404,
            detail="Business not found",
        )

    return business


def get_tenant_db(
    business_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Open the database belonging to the authenticated business.

    The database name and credentials are obtained only from
    the trusted central tenant registry.
    """

    # First verify that this user owns the requested business.
    owned_business(business_id, user, db)

    # Find the registered tenant database.
    registry = (
        db.query(TenantDatabase)
        .filter(
            TenantDatabase.business_id == business_id
        )
        .first()
    )

    if not registry:
        raise HTTPException(
            status_code=404,
            detail="Tenant database not found",
        )

    if registry.status != "ready":
        raise HTTPException(
            status_code=503,
            detail="Tenant database is not ready",
        )

    try:
        password = decrypt_secret(registry.encrypted_password)

        admin_url = make_url(settings.tenant_admin_url)

        tenant_url = admin_url.set(
            username=registry.database_username,
            password=password,
            database=registry.database_name,
        )

        engine, TenantSession = create_tenant_session(
            tenant_url.render_as_string(hide_password=False)
        )

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Could not establish tenant database connection",
        )

    tenant_db = TenantSession()

    try:
        yield tenant_db

    finally:
        tenant_db.close()
        engine.dispose()
