# LocalLift — Disaster Recovery & Backup Strategy (Phase 8)

**Status:** Documented procedure complete (**Implemented but not externally verified** — live restore test requires a provisioned staging PostgreSQL database).

---

## 1. Recovery Objectives (Initial Targets)
- **RPO (Recovery Point Objective):** ≤ 24 hours with daily automated snapshots (≤ 5–15 minutes once PITR is enabled on paid Postgres tier).
- **RTO (Recovery Time Objective):** ≤ 60 minutes (restore DB dump + redeploy Render/Vercel services from tagged commit).

## 2. Backup Layers & Retention
1. **Managed PostgreSQL Automated Backups:** Daily snapshots retained 7–30 days depending on plan (enable PITR for production).
2. **Pre-Migration Logical Backup (`pg_dump`):** Mandatory before every production Alembic migration (see `docs/backup-restore.md`).
3. **Storage Assets (Future Cloudinary):** Once Cloudinary adapter is enabled, enable auto-backup / versioning or scheduled asset export. Do not rely on Render's ephemeral local disk.
4. **Access Restrictions:** Restrict backup buckets and DB dashboards to owner/admin accounts with 2FA; encrypt backups at rest; never store `.dump`/`.bak`/`.sql` files in Git (now excluded in `.gitignore`).

## 3. Staging Restore Drill (Mandatory Before Production Launch)
1. Take backup from staging DB (`locallift_staging_YYYYMMDD.dump`).
2. Create a **separate empty scratch database** (`locallift_restore_drill`). **Never overwrite production or active staging.**
3. Run `pg_restore --clean --if-exists --no-owner --no-acl -d "$RESTORE_DRILL_URL" locallift_staging_YYYYMMDD.dump`.
4. Verify `alembic current` matches the deployed app revision.
5. Spot-check row counts on `users`, `businesses`, `products`, `orders`, `invoices`, `subscription_plans`, and `audit_logs`.
6. Record actual elapsed restore time against RTO target and delete the scratch DB.

## 4. Migration Rollback Strategy
- Prefer **forward-fix migrations** over destructive `downgrade` on live data.
- For breaking schema changes, use expand-and-contract (add nullable column → deploy code → backfill → tighten constraint).
- If a migration fails mid-run, restore the pre-migration `pg_dump` to a clean database, swap `DATABASE_URL`, and investigate offline.
