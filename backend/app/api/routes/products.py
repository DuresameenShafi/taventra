
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import User
from app.models.tenant import Product
from app.schemas.catalog import ProductIn
from app.api.deps import get_current_user, get_tenant_db


router = APIRouter(
    prefix="/businesses/{business_id}/products",
    tags=["products"],
)


@router.get("")
def list_products(
    business_id: str,
    tenant_db: Session = Depends(get_tenant_db),
):
    return tenant_db.query(Product).all()


@router.post("", status_code=201)
def create_product(
    business_id: str,
    data: ProductIn,
    tenant_db: Session = Depends(get_tenant_db),
):
    product = Product(**data.model_dump())

    tenant_db.add(product)
    tenant_db.commit()
    tenant_db.refresh(product)

    return product


@router.patch("/{product_id}")
def update_product(
    business_id: str,
    product_id: str,
    data: ProductIn,
    tenant_db: Session = Depends(get_tenant_db),
):
    product = tenant_db.get(Product, product_id)

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    for key, value in data.model_dump().items():
        setattr(product, key, value)

    tenant_db.commit()
    tenant_db.refresh(product)

    return product


@router.delete("/{product_id}", status_code=204)
def delete_product(
    business_id: str,
    product_id: str,
    tenant_db: Session = Depends(get_tenant_db),
):
    product = tenant_db.get(Product, product_id)

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    tenant_db.delete(product)
    tenant_db.commit()

    return Response(status_code=204)
