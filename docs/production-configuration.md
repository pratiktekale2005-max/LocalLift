# LocalLift — Production Configuration Guide

## 1. Deployment Topology
- **Frontend:** Vercel (`frontend/` root directory, `npm run build`)
- **Backend:** Render Web Service (`backend/` root directory)
  - Pre-deploy command: `alembic upgrade head && python -m app.scripts.seed_categories && python -m app.scripts.seed_festivals && python -m app.scripts.seed_plans`
  - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
  - Health check path: `/api/v1/health`
- **Database:** Managed PostgreSQL 17/18/19 (Render / Neon / Supabase) with TLS (`sslmode=require`).

## 2. Required Production Environment Variables
```text
APP_ENV=production
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require
JWT_SECRET_KEY=<generate 48-byte URL-safe secret>
CORS_ORIGINS=https://your-domain.in
FRONTEND_URL=https://your-domain.in
COOKIE_SECURE=true
COOKIE_SAMESITE=lax
AI_PROVIDER=none   # set gemini or openai with matching key when ready
PAYMENT_PROVIDER=none  # keep test keys first (rzp_test_...) before live approval
STORAGE_PROVIDER=local # switch to cloudinary once credentials are configured
EMAIL_PROVIDER=console # switch to smtp once transactional email is ready
```

## 3. Pre-Launch Checklist
- Rotate all secrets and verify `.env` is excluded by `.gitignore`.
- Initialize Git repository and push to private GitHub repo.
- Run `alembic upgrade head` against production PostgreSQL and verify `/api/v1/health` returns `database.status: "connected"`.
- Create initial `super_admin` user securely via DB/CLI (never via public endpoint).
- Test Razorpay **test mode** checkout + webhook idempotency before ever switching to live keys.
