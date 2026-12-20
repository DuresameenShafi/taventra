# Taventra API (first backend foundation)

FastAPI + PostgreSQL + SQLAlchemy 2.x. This first foundation implements password-hashed signup/login, JWT bearer authentication, owner-scoped business and product endpoints, and published-only public store/catalog reads.

## 1. Requirements
- Python 3.11+
- PostgreSQL 14+
- Node.js 18+ for the existing React frontend

## 2. Create the database

```sql
CREATE DATABASE taventra;
```

## 3. Configure and run the API

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set `DATABASE_URL` to your PostgreSQL username/password/database. Set a long random `SECRET_KEY` before using anything beyond local development.

```bash
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs. Health check: http://localhost:8000/health.

Development startup creates tables automatically. For migration-based environments, initialise Alembic and generate/apply a migration:

```bash
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
```

## API routes currently included
- `POST /api/v1/auth/signup`
- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `POST /api/v1/auth/password-reset-request` (placeholder; no email delivery)
- `GET, POST /api/v1/businesses`
- `GET /api/v1/businesses/{business_id}`
- `PATCH /api/v1/businesses/{business_id}/settings`
- `GET, POST /api/v1/businesses/{business_id}/products`
- `PATCH, DELETE /api/v1/businesses/{business_id}/products/{product_id}`
- `GET /api/v1/stores/{slug}` (published stores only)
- `GET /api/v1/stores/{slug}/products` (active products only)

## Important implementation notes
- Every dashboard business/product route checks the authenticated user's ownership on the server.
- Public storefront reads expose only published stores and active products.
- This initial schema uses `business_id`-scoped rows in one PostgreSQL database. The Taventra BRD's stronger database-per-tenant routing (central registry plus separate tenant databases) is a distinct next implementation step; do not describe this starter as database-per-tenant isolation yet.
- Order checkout, analytics aggregation, chatbot/Gemini integration, upload storage, and the React HTTP service adapter are not yet implemented. Existing frontend mock services remain active until the adapter is completed and tested.
- JWT is currently returned as a bearer token for local integration. Before production, move to secure httpOnly cookie handling and add refresh/revocation strategy, rate limiting, and HTTPS.
