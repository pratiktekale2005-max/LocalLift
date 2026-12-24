# LocalLift — PostgreSQL Development Setup Guide

PostgreSQL (`psql`) and Docker are not yet installed on this machine. Follow **Option A** (fastest, cloud free tier) or **Option B** (local Windows install) to connect a real PostgreSQL database to Phase 2.

---

## Option A: Managed Development PostgreSQL (Recommended — 2 Minutes)

### Neon (Free Tier)
1. Sign up at https://neon.tech and create a project named `locallift-dev` (region: Singapore/Mumbai closest to India).
2. Copy the PostgreSQL connection string (`postgresql://USER:PASSWORD@HOST/DBNAME?sslmode=require`).
3. Change the scheme to use the `psycopg` (psycopg3) driver:
   ```text
   DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/DBNAME?sslmode=require
   ```

### Supabase / Render Postgres
- Same steps: copy the **direct / session** PostgreSQL URI (avoid transaction-pooler ports for Alembic migrations) and replace `postgresql://` with `postgresql+psycopg://` (keep `?sslmode=require`).

---

## Option B: Local PostgreSQL on Windows
1. Download PostgreSQL 17/18 from https://www.postgresql.org/download/windows/ (or install via `winget install PostgreSQL.PostgreSQL.17`).
2. Create a database and dedicated user:
   ```sql
   CREATE USER locallift WITH PASSWORD 'CHANGE_TO_STRONG_PASSWORD';
   CREATE DATABASE locallift_dev OWNER locallift;
   ```
3. Set:
   ```text
   DATABASE_URL=postgresql+psycopg://locallift:CHANGE_TO_STRONG_PASSWORD@localhost:5432/locallift_dev
   ```

---

## Apply Migrations & Seed Categories

1. Create `backend/.env` from `.env.example` and generate a strong JWT secret:
   ```powershell
   .\backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
   Put the output in `backend/.env` as `JWT_SECRET_KEY=...` alongside your `DATABASE_URL=...`.
2. Run Alembic migrations:
   ```powershell
   Set-Location "d:\My Data\Desktop\LocalLift\backend"
   .\.venv\Scripts\alembic.exe upgrade head
   ```
3. Seed the multilingual business categories (`en` / `mr` / `hi`):
   ```powershell
   .\.venv\Scripts\python.exe -m app.scripts.seed_categories
   ```
4. Verify health:
   Start `uvicorn app.main:app --reload --port 8000` and open `http://localhost:8000/api/v1/health`. Confirm `database.status` is `"connected"`.
