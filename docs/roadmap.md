# LocalLift — Development Roadmap

**Start Date:** 24 December 2026  
**Approach:** Phased, pilot-ready SaaS build prioritizing security, reliability, and mobile UX.

---

## Phase Overview

| Phase | Name | Key Deliverables | Status |
| --- | --- | --- | --- |
| **Phase 0** | Research & Planning | Workspace inspection, stack compatibility, SRS, architecture, ER diagram, API spec, security checklist, UI spec | **Completed (Day 1)** |
| **Phase 1** | Project Foundation | Next.js 16 + Tailwind v4 frontend, FastAPI + SQLAlchemy 2 + Alembic backend, env templates, health check, base UI components, Homepage & Dashboard UI shell | **In Progress (Day 1 verified baseline)** |
| **Phase 2** | Auth & Business Management | Register/Login/Logout, Argon2id hashing, JWT + refresh cookie rotation + replay detection, CSRF, rate limiting, email verification & password reset, RBAC, business categories seed (EN/MR/HI), business onboarding & settings, logo upload validation, frontend integration, pytest suite | **Code & Automated Tests Complete (Live PostgreSQL connection pending user `DATABASE_URL`)** |
| **Phase 3** | Core Business Platform | Real DB dashboard KPIs, Digital Storefront Builder & `/store/[slug]` (+ sitemap/robots/SEO), Product Catalogue CRUD + image uploads, Customer CRM + DPDP consent/anonymisation, Enquiries (+ spam honeypot/duplicate guard/conversion), Orders (+ backend price snapshots), WhatsApp click-to-chat, EN/MR/HI translations, pytest suite | **Code & Automated Tests Complete (Live PostgreSQL connection pending user `DATABASE_URL`)** |
| **Phase 4** | AI Business Assistant, Smart Analytics & Inventory | Provider-independent Gemini/OpenAI layer, isolated prompt templates, AI Assistant, Marketing Generator & drafts, Indian Festival Calendar, Analytics (+ CSV export), Business Insights, Inventory Management (+ atomic order stock integration & alerts), Stock Forecasting, Notifications Center, Super Admin overview | **Code & Automated Tests Complete (Live PostgreSQL & AI API keys pending user `.env`)** |
| **Phase 5** | Business Invoices, Subscriptions & Payments | Business invoices + reportlab A4 PDFs, partial payments, configurable SaaS plans & dynamic entitlements (`seed_plans.py`), Razorpay test-mode abstraction + HMAC verification + idempotent webhooks, `/pricing`, `/dashboard/invoices`, `/dashboard/subscription`, `/dashboard/billing`, `/admin/billing`, email hooks | **Code & Automated Tests Complete (Live PostgreSQL & Razorpay/SMTP keys pending user `.env`)** |
| **Phase 6** | Customer Experience, Storefront Builder, Reviews, PWA & Support | Themes + draft/publish isolation, QR SVG download, visitor analytics, `Sahyadri Foods & Masale` read-only `/demo`, verified reviews + moderation, Marathi-first 10-step onboarding, safe PWA (`manifest.webmanifest`, `sw.js`, `/offline`), support tickets with hidden admin notes, Super Admin management & audit logs | **Code & Automated Tests Complete (Live PostgreSQL & external keys pending user `.env`)** |
| **Phase 7** | Production Readiness, Security Hardening & QA | Full project audit, combined Phase 1–7 pytest suite, HTTP security headers & `X-Request-Id` correlation IDs, 4 missing Super Admin UI pages (`/admin/businesses`, `/admin/reviews`, `/admin/support`, `/admin/audit-logs`), SEO canonical/JSON-LD/`robots.txt` hardening, Alembic deprecation cleanup, dependency checks, performance/accessibility/backup/production docs | **Code & Automated Tests Complete (Live PostgreSQL & external keys pending user `.env`)** |
| **Phase 8** | Deployment & Staging Readiness | Git init (`main` + `staging`), `render.yaml` & `frontend/vercel.json`, `.github/workflows/ci.yml`, PostgreSQL URL normalization & pooling, startup secret validation (`v0.8.0`), verified cloud pricing & DR/monitoring/env/staging docs | **Deployment Prep Complete — Awaiting user credentials & approval for cloud staging push (SMTP/Cloudinary adapters pending)** |

---

## Day 2 Next Steps (Immediate Priority)

1. Install & configure local PostgreSQL (or connect a cloud dev Postgres URL such as Neon/Supabase/Render) and update `.env`.
2. Create initial SQLAlchemy 2.x models (`users`, `businesses`, `business_members`, `business_categories`, `user_sessions`) and run the first Alembic migration.
3. Seed Maharashtra business categories cleanly via a dedicated CLI seed script.
4. Implement `/api/v1/auth` (register, login, logout, refresh, `/me`) with Argon2 hashing, `HttpOnly` cookies, and pytest integration tests.
5. Wire `/login`, `/register`, and onboarding forms in Next.js with React Hook Form + Zod.
