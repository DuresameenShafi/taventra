from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.router import api_router
from app.db.session import Base, engine
from app import models  # noqa: F401 - registers SQLAlchemy models

app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list,
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(api_router, prefix="/api/v1")

@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}

@app.on_event("startup")
def startup():
    # Convenient for local MVP setup. Use Alembic migrations for shared environments.
    if settings.environment == "development":
        Base.metadata.create_all(bind=engine)
