# LocalLift — PostgreSQL Backup & Restore Guide

## 1. Automated Backups (Managed PostgreSQL)
- Enable daily automated snapshots and Point-in-Time Recovery (PITR) on Render Postgres, Neon, or Supabase.

## 2. Manual Logical Backup (`pg_dump`)
```bash
pg_dump --format=custom --no-owner --no-acl "$DATABASE_URL" > locallift_backup_$(date +%Y%m%d).dump
```
Store encrypted backups off-site; never commit `.dump` or `.sql` backups to Git.

## 3. Restore Test (`pg_restore`)
Always verify restores on a **separate staging database** before production emergencies:
```bash
pg_restore --clean --if-exists --no-owner --no-acl -d "$STAGING_DATABASE_URL" locallift_backup_YYYYMMDD.dump
```
After restoring:
1. Run `alembic current` to confirm migration revision matches application version.
2. Probe `/api/v1/health` and verify row counts on `users`, `businesses`, `orders`, and `invoices`.
