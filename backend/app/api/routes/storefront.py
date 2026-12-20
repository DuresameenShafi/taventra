
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.engine import make_url

from app.db.session import get_db
from app.models import Business, TenantDatabase
from app.models.tenant import Product
from app.core.config import settings
from app.services.encryption import decrypt_secret
from app.db.tenant_session import create_tenant_session

router = APIRouter(prefix="/stores", tags=["public storefront"])


@router.get("/{slug}")
def get_store(slug: str, db: Session = Depends(get_db)):
    store = (
        db.query(Business)
        .filter(
            Business.slug == slug,
            Business.published.is_(True),
        )
        .first()
    )

    if not store:
        raise HTTPException(status_code=404, detail="Store not found")

    return {
        "id": store.id,
        "name": store.name,
        "slug": store.slug,
        "type": store.type,
        "description": store.description,
        "email": store.email,
        "phone": store.phone,
        "address": store.address,
        "logo": store.logo,
        "storeSettings": store.store_settings or {},
    }


@router.get("/{slug}/products")
def get_store_products(slug: str, db: Session = Depends(get_db)):
    # Find the published store in the central database.
    store = (
        db.query(Business)
        .filter(
            Business.slug == slug,
            Business.published.is_(True),
        )
        .first()
    )

    if not store:
        raise HTTPException(status_code=404, detail="Store not found")

    # Find this store's tenant database registration.
    registry = (
        db.query(TenantDatabase)
        .filter(TenantDatabase.business_id == store.id)
        .first()
    )

    if not registry or registry.status != "ready":
        raise HTTPException(
            status_code=503,
            detail="Store database is not available",
        )

    engine = None
    tenant_db = None

    try:
        # Reconstruct the tenant connection using trusted registry data.
        admin_url = make_url(settings.tenant_admin_url)
        password = decrypt_secret(registry.encrypted_password)

        tenant_url = admin_url.set(
            username=registry.database_username,
            password=password,
            database=registry.database_name,
        )

        engine, TenantSession = create_tenant_session(
            tenant_url.render_as_string(hide_password=False)
        )

        tenant_db = TenantSession()

        # Read active products only from this store's tenant database.
        products = (
            tenant_db.query(Product)
            .filter(Product.status == "active")
            .all()
        )

        return products

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Unable to load store products",
        )

    finally:
        if tenant_db is not None:
            tenant_db.close()

        if engine is not None:
            engine.dispose()
