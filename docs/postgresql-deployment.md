# LocalLift — PostgreSQL Deployment & Verification Runbook

**Status:** **Awaiting user credentials** (no live PostgreSQL instance is provisioned or tested yet; SQLite tests do **not** constitute PostgreSQL verification).

---

## 1. Driver & Connection Hardening (Completed in Phase 8)
- `backend/app/core/database.py` includes `normalize_database_url()`: automatically rewrites legacy `postgres://` and `postgresql://` provider URLs (including Neon default URLs) to `postgresql+psycopg://` (matching `psycopg[binary]>=3.2.0`).
- `backend/migrations/env.py` now also normalizes `DATABASE_URL` and passes it directly to `create_engine()` (avoiding `configparser` `%`-interpolation crashes on special characters in Neon passwords).
- PostgreSQL pool defaults configured: `pool_pre_ping=True`, `pool_size=5`, `max_overflow=10`, `pool_recycle=1800`, `pool_timeout=30`, `connect_timeout=10`.
- Always append `?sslmode=require` to managed PostgreSQL URLs.

### Render Free-Plan Migration Strategy (Staging)
- Render restricts `preDeployCommand` to **paid compute plans (Starter and above)**, so `preDeployCommand` is removed from the staging `free` Blueprint in `render.yaml`.
- Do **not** run Alembic inside `startCommand` (Free services spin down after 15 min of inactivity, triggering migrations on every cold start) and avoid coupling `buildCommand` to live DB mutations (fails if `DATABASE_URL` is not yet entered or during rollback builds).
- **Recommended staging workflow:** Run `alembic upgrade head` and the three idempotent seed scripts explicitly against **Neon PostgreSQL** before triggering a Render deploy (from your local machine or a future manual `workflow_dispatch` GitHub Action). When moving back to a paid Starter plan in production, re-enable `preDeployCommand`.

## 2. Provisioning & Initial Setup (Staging First)
1. Provision a **separate staging** PostgreSQL 16+ database (e.g., Neon Free or Render Basic). Never reuse production databases for staging.
2. Set `DATABASE_URL` in Render staging environment variables (`sync: false`).
3. Verify connectivity before running migrations:
   ```bash
   psql "$DATABASE_URL" -c "SELECT version(), current_database(), current_setting('timezone');"
   ```
4. Back up (even on fresh/upgrading DBs before migrations):
   ```bash
   pg_dump --format=custom --no-owner --no-acl "$DATABASE_URL" > pre_migration_$(date +%Y%m%d_%H%M).dump
   ```
5. Run migrations in order (all 5 revisions `20261224_0001` → `0005`):
   ```bash
   cd backend
   alembic upgrade head
   alembic current
   ```
6. Run idempotent seeds:
   ```bash
   python -m app.scripts.seed_categories
   python -m app.scripts.seed_festivals
   python -m app.scripts.seed_plans
   ```
7. Create initial `super_admin` securely (never hardcode credentials in code or Git):
   - Register a user via `/register` with a strong unique password, then promote **only that row** via `psql`:
     ```sql
     UPDATE users SET platform_role = 'super_admin', email_verified = true WHERE email = '<ADMIN_EMAIL>';
     ```

## 3. Mandatory Live PostgreSQL Verification Checklist
Execute on **staging PostgreSQL** before declaring PostgreSQL compatibility complete:
- [ ] Fresh `alembic upgrade head` completes with 0 errors across all 5 revisions.
- [ ] Re-running seeds is idempotent (no duplicates).
- [ ] `/api/v1/health` returns `database.status == "connected"`.
- [ ] Verify foreign keys, composite `business_id` indexes, partial unique SKU index, unique constraints (`slug`, `order_number`, `invoice_number`, `webhook_event_id`, `reviews.order_id`).
- [ ] Verify UTC `TIMESTAMPTZ` storage and consistent API ISO-8601 output.
- [ ] Verify transaction rollback on intentional error inside a session.
- [ ] Run two concurrent requests deducting the last unit of product stock — confirm atomic guard prevents negative stock and duplicate deduction.
- [ ] Run two concurrent invoice creations for the same business — confirm zero duplicate `invoice_number` values.
- [ ] Confirm `DATABASE_URL` credentials are never printed in application or CI logs.

## 4. Database Safety Rules
- Never run `DROP DATABASE`, `TRUNCATE`, or destructive downgrades on production.
- Never copy production customer PII into development or staging.
- Always back up before schema migrations.
