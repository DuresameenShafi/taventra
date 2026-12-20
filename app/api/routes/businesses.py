import re
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import Business, User
from app.schemas.catalog import BusinessIn
from app.api.deps import get_current_user, owned_business

router = APIRouter(prefix="/businesses", tags=["businesses"])

def slugify(value: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", value.lower())).strip("-") or "store"

@router.get("")
def list_businesses(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Business).filter(Business.owner_id == user.id).all()

@router.post("", status_code=201)
def create_business(data: BusinessIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    base = slugify(data.name); slug = base; n = 2
    while db.query(Business).filter(Business.slug == slug).first():
        slug = f"{base}-{n}"; n += 1
    business = Business(owner_id=user.id, name=data.name.strip(), slug=slug, type=data.type,
        description=data.description, email=data.email, phone=data.phone, address=data.address,
        logo=data.logo, published=False, store_settings={}, chatbot_config={})
    db.add(business); db.commit(); db.refresh(business)
    return business

@router.get("/{business_id}")
def get_business(business_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return owned_business(business_id, user, db)

@router.patch("/{business_id}/settings")
def update_settings(business_id: str, settings: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    business = owned_business(business_id, user, db)
    published = settings.pop("published", None)
    if published is not None: business.published = bool(published)
    business.store_settings = {**(business.store_settings or {}), **settings}
    db.commit(); db.refresh(business)
    return business
