# LocalLift — Phase 8 Deployment Plan (Staging-First)

**Date:** 24 December 2026  
**Approach:** Staging deployment first. No live payments, DNS changes, or public launch until explicit user approval.

---

## 1. Deployment Architecture

```mermaid
flowchart LR
    U["Users / Mobile PWA"] --> V["Vercel (Next.js 16 Frontend)"]
    V -->|"HTTPS /api/v1 + HttpOnly Cookies"| R["Render (FastAPI Backend, Singapore)"]
    R -->|"TLS sslmode=require (psycopg3)"| DB["Managed PostgreSQL (Neon or Render)"]
    R -.->|"Optional"| AI["Gemini / OpenAI API"]
    R -.->|"Test Mode First"| RZ["Razorpay API + Webhooks"]
    R -.->|"Pending Adapter"| CL["Cloudinary Storage"]
    R -.->|"Pending Adapter"| EM["SMTP Email"]
```

## 2. Hosting Recommendations & Verified Pricing (December 2026)

| Component | Provider | Recommended Tier (Staging) | Recommended Tier (Production) | Pricing Source Note |
| --- | --- | --- | --- | --- |
| **Frontend** | Vercel | Hobby ($0/mo, non-commercial testing only) | Pro ($20/seat/mo, includes $20 usage credit, 1 TB transfer) | Verified via Vercel pricing summaries |
| **Backend API** | Render | Starter Web Service ($7/mo, 512 MB RAM, Singapore — no spin-down) | Starter ($7/mo) or Standard ($25/mo, 2 GB RAM) as traffic grows | Verified via Render pricing (Free tier spins down after 15 min) |
| **PostgreSQL** | Neon (or Render Postgres) | Neon Free ($0/mo, 100 CU-hr/mo/project, scale-to-zero) | Render Postgres Basic ($6/mo, 256 MB RAM) or Neon Launch ($0.106/CU-hr + $0.35/GB-mo) | Verified via Neon & Render pricing (Render Free DB expires in 30 days) |
| **Estimated Monthly Total** | — | **~$7/mo** (Render Starter + free staging Vercel/Neon) | **~$33–$50/mo** (Vercel Pro + Render Starter/Std + managed Postgres) | Excludes domain, AI API usage, SMTP, Cloudinary, and Razorpay transaction fees |

## 3. Infrastructure Requirements & Credentials Needed
1. GitHub repository (private) — push only after user approval.
2. Vercel project (`Root Directory: frontend`, `vercel.json` included).
3. Render Web Service (`render.yaml` Blueprint in repo root, `rootDir: backend`, `region: singapore`, `autoDeploy: false`).
4. Managed PostgreSQL connection string with `?sslmode=require` (separate databases for staging and production).
5. Custom domain (recommended: `staging.locallift.in` + `api-staging.locallift.in` for staging; `locallift.in` + `api.locallift.in` for production) so `COOKIE_DOMAIN` + `SameSite=Lax` auth cookies stay first-party.
6. Optional keys: `GEMINI_API_KEY` or `OPENAI_API_KEY`, `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` / `RAZORPAY_WEBHOOK_SECRET` (**test mode `rzp_test_...` first**).

## 4. Known Deployment Risks & Mitigations
| Risk | Mitigation |
| --- | --- |
| Cross-site cookie blocking on `*.vercel.app` ↔ `*.onrender.com` | Use custom subdomains (`staging.locallift.in` + `api-staging.locallift.in`) with `COOKIE_DOMAIN=.locallift.in` & `SameSite=Lax`, OR temporarily set `COOKIE_SAMESITE=none` + `COOKIE_SECURE=true` during initial subdomain-less staging. |
| Ephemeral disk on Render for `STORAGE_PROVIDER=local` | Local uploads reset on container redeploy. Implement Cloudinary upload adapter before real merchant photo launches (`storage.py` currently returns `503 STORAGE_ADAPTER_PENDING`). |
| SMTP email delivery not yet wired | `email.py` logs warnings and returns `False` even when `EMAIL_PROVIDER=smtp`. Complete SMTP adapter before requiring live email verification/password reset emails. |
| SQLite tests ≠ PostgreSQL verification | Run full migration + concurrency tests on real staging PostgreSQL immediately after provisioning (see `docs/postgresql-deployment.md`). |
| Render Free tier cold starts / 30-day DB expiry | Use Starter ($7/mo) for API and Neon Free or Render Paid ($6/mo+) for staging DB. |

## 5. Rollback Strategy
- **Frontend (Vercel):** Instant one-click rollback to previous deployment in Vercel Deployments UI.
- **Backend (Render):** Roll back to previous healthy deploy SHA; `autoDeploy: false` prevents accidental bad pushes.
- **Database (PostgreSQL):** Take a logical `pg_dump` snapshot before any migration (`docs/backup-restore.md`). Never auto-run destructive downgrades in production; test rollbacks on a staging clone first.

## 6. Pending User Decisions (Approval Gates)
1. Approve GitHub remote repo creation & push of `main` and `staging` branches.
2. Confirm hosting choices (**Vercel + Render + Neon** vs all-Render) and budget (~$7/mo staging).
3. Supply custom domain name (if owned) and approve DNS records.
4. Provide staging PostgreSQL `DATABASE_URL` and optional `rzp_test_...` / AI keys via provider secret dashboards (never commit to chat/Git).
