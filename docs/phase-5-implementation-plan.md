# LocalLift — Phase 5 Implementation Plan

**Date:** 24 December 2026  
**Scope:** Business Invoices + PDF Generation + SaaS Subscription Plans & Entitlements + Payment Gateway Abstraction (Razorpay Test Mode) + Webhooks + Billing UI + Super Admin Billing Panel + Email Notification Hooks

---

## 1. Pre-Implementation Audit Summary
- **Verified Baseline:** Phases 0–4 complete (`21 passed` pytest tests, clean Next.js 16.5.3 build with 23 routes, TypeScript strict check green, `0` npm vulnerabilities).
- **External Services Status:** PostgreSQL, AI API keys, SMTP, Cloudinary, and Razorpay credentials are **not yet configured** in `backend/.env`. All payment & email code will default safely to test/unconfigured/console mode without fabricating live charges or sent emails.
- **Preserved Architecture:** Extend existing SQLAlchemy 2.x + Alembic + FastAPI `/api/v1` + Next.js App Router + Tailwind v4 + EN/MR/HI `LanguageProvider`.

---

## 2. Implementation Sequence
1. **Models & Migration (`20261224_0004_phase5_billing.py`):**
   - Business Invoices: `invoices`, `invoice_items`, `invoice_payments`
   - SaaS Billing: `subscription_plans`, `plan_entitlements`, `business_subscriptions`, `payment_transactions`, `payment_webhook_events`, `billing_history`, `subscription_audit_logs`
2. **Invoice APIs & PDF Generation:**
   - Backend-calculated subtotal, discount, configurable tax (never auto-applying unconfigured GST), total, paid/outstanding balance, duplicate invoice number prevention per tenant.
   - Generate from existing Order or manually. Partial payments + payment history + cancel with audit log.
   - Downloadable A4 PDF (`reportlab` with safe fallback warning if unavailable; honest draft/estimate labels & non-statutory GST disclaimer).
3. **Plans, Entitlements & Seed Script (`seed_plans.py`):**
   - Seed configurable `free` (₹0), `starter` (₹199), `growth` (₹499), `pro` (₹999) experimental plans + dynamic `plan_entitlements` rows (Super Admin editable — zero hardcoded limits scattered across routes!).
   - Centralized `entitlements.py` service enforcing `max_products`, `monthly_ai_requests`, `max_staff`, `inventory_enabled`, `advanced_analytics_enabled`, `custom_storefront_enabled`.
   - Downgrades preserve all existing customer/product data safely!
4. **Payment Provider Abstraction & Razorpay Test Integration:**
   - `PaymentProvider` interface + `RazorpayProvider` (`httpx` order creation, HMAC-SHA256 checkout signature verification, HMAC-SHA256 webhook signature verification) + `UnconfiguredPaymentProvider`.
   - Idempotent webhook handler deduplicating `provider_event_id` in `payment_webhook_events`.
   - Subscriptions activate **ONLY** after verified server-side signature or webhook confirmation.
5. **Email Notification Hooks:**
   - Extend `app/services/email.py` with invoice & subscription email hooks (console dev mode honestly reports non-delivery in production).
6. **Super Admin Billing API & Panel:**
   - Aggregate subscriptions, active paid count, free users, MRR estimate, plan distribution, failed payments, cancellations, plan & entitlement CRUD.
7. **Frontend Pages:**
   - `/pricing` (public DB-backed/honest plan comparison)
   - `/dashboard/invoices` (summary KPIs, create manual or from order, record payment, edit draft, cancel, download PDF)
   - `/dashboard/subscription` (current plan, usage meters, upgrade checkout, cancel)
   - `/dashboard/billing` & `/dashboard/billing/history` (LocalLift subscription billing & payment history — clearly separate from customer invoices!)
   - `/admin/billing` (Super Admin billing & plan configuration)
8. **Automated Tests & Docs:**
   - `backend/tests/test_phase5_billing.py` using mocked payment providers (zero real charges).
   - Run `pytest -v`, `npm run typecheck`, `npm run build`, smoke probes, update docs + write `docs/progress-phase-5.md`.
