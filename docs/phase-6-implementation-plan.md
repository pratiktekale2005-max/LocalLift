# LocalLift — Phase 6 Implementation Plan

**Date:** 24 December 2026  
**Scope:** Storefront Builder + Themes + Draft/Publish + Live Preview + Demo Business (`Sahyadri Foods & Masale`, Karmala, Maharashtra) + Reviews & Ratings + Marathi-First 10-Step Onboarding + PWA + Support Ticket System + Super Admin Management + QR Codes & Sharing + Privacy-Safe Visitor Analytics

---

## 1. Pre-Implementation Audit
- **Verified Baseline:** Phases 0–5 complete (`24 passed` pytest tests, Next.js 16.5.3 build with 29 routes, TypeScript strict check green, `0` npm vulnerabilities).
- **External Services Status:** PostgreSQL, AI API keys, Razorpay, SMTP, and Cloudinary remain unconfigured in `backend/.env`. All tests run against isolated temporary SQLite databases with zero paid external API calls.

## 2. Implementation Sequence
1. **Models & Migration (`20261224_0005_phase6_customer_exp.py`):**
   - Extend `storefront_settings` with `theme` (`grocery`, `clothing`, `food`, `masala`, `services`, `retail`), `about_section`, `contact_note`, `draft_config` (JSON/JSONB), `is_published` (`bool`).
   - Add `reviews` (eligible order token verification, unique per order, moderation status `pending`/`published`/`rejected`/`reported`, owner response, optional AI sentiment label).
   - Add `support_tickets` & `support_messages` (`is_internal_note` strictly restricted to `super_admin`!).
   - Extend `businesses` with `onboarding_step` (`int`, default `1`) and `onboarding_completed` (`bool`, default `false`).
2. **Backend APIs:**
   - Storefront themes, draft preview (`draft_config` never exposed publicly!), publish action, privacy-safe visitor analytics summary (`GET /api/v1/storefront/analytics`), standards-compliant SVG QR code endpoint (`GET /api/v1/storefront/qr`) using ReportLab's built-in QR generator (zero extra packages!).
   - Reviews API (`/api/v1/reviews`): order-linked review token generation (owner/staff), public verified submission, duplicate guard, rate limit, moderation (`pending`/`published`/`rejected`/`reported`), owner response, report abuse, Super Admin moderation queue.
   - Support Ticket API (`/api/v1/support`): tenant ticket CRUD, safe attachment validation, conversation replies, admin internal notes (never returned to business owners!), status workflow (`open`, `in_progress`, `waiting_customer`, `resolved`, `closed`).
   - Super Admin Management API (`/api/v1/admin/*`): businesses (activate/suspend), users, categories, review moderation, audit log viewer, support queue — all RBAC-checked & audit-logged.
3. **Demo Business — Sahyadri Foods & Masale (Karmala, Maharashtra):**
   - Strictly read-only interactive `/demo` hub & storefront preview clearly labelled **“Fictional Demonstration Data”** with CTAs to create a free LocalLift account.
4. **Marathi-First 10-Step Onboarding (`/onboarding`):**
   - Defaults to **मराठी (`mr`)**, switches smoothly to English or Hindi, saves progress, supports skip options where sensible, progress bar, simple everyday language.
5. **PWA (`manifest.ts`, SVG icons, `sw.js`, `/offline`, `InstallPrompt`):**
   - Safe static-shell caching only — **never** caches `/api/`, auth cookies, CRM, or payment endpoints.
6. **Frontend Screens:**
   - Enhanced `/dashboard/storefront` (theme picker, draft/publish, live preview, QR download & share, visitor analytics!)
   - `/dashboard/reviews`, `/dashboard/support`, `/demo`, `/admin/support`, `/admin/reviews`, `/admin/businesses`, `/admin/audit-logs`, `/offline`
7. **Automated Tests & Documentation:**
   - `backend/tests/test_phase6_customer_exp.py`
   - Run `pytest -v`, `npm run typecheck`, `npm run build`, and HTTP 200 smoke probes.
