# LocalLift — Phase 4 Implementation Plan

**Date:** 24 December 2026  
**Scope:** AI Business Assistant + Marketing Content Generator + Festival Calendar + Smart Analytics + Business Insights + Inventory Management & Forecasting + Notification Center + Super Admin Usage Metrics

---

## 1. Pre-Implementation Audit Summary
- **Existing Verified Baseline:** Phases 0–3 complete with `17 passed` pytest tests, clean Next.js 16.5.3 build (15 routes), TypeScript strict check green, `0` npm vulnerabilities (`zod@^4.6.7`).
- **Known Environment Gaps:** No `.git` repo initialized yet; no `backend/.env` (`DATABASE_URL`, `JWT_SECRET_KEY`, `GEMINI_API_KEY` / `OPENAI_API_KEY` not set); PostgreSQL/Docker not installed locally. All automated tests run on isolated temporary SQLite databases with mocked AI providers.
- **Preserved Architecture:** Extend existing SQLAlchemy 2.x + Alembic + FastAPI `/api/v1` + Next.js App Router + Tailwind v4 + EN/MR/HI `LanguageProvider` without breaking Phases 1–3.

---

## 2. Implementation Sequence
1. **Database Models & Alembic Migration (`20261224_0003_phase4_intelligence.py`):**
   - `inventory_settings`, `inventory_movements`
   - `orders.stock_deducted` & `orders.stock_restored` flags (prevents double deduction/restoration!)
   - `notifications`
   - `ai_usage_logs`, `ai_generated_contents`, `marketing_campaigns`, `festival_calendar_entries`
   - `business_insights`
2. **Inventory Management Backend & Order Integration:**
   - Opening stock, threshold, reorder quantity, supplier details
   - Atomic stock adjustments with `inventory_movements` ledger (no negative stock unless `allow_negative_stock=True`)
   - Order lifecycle hook: deduct stock once when order moves to `confirmed`/`processing`/`ready`/`completed` (or on creation if confirmed), restore once on `cancelled`, raise low/out-of-stock notifications automatically.
3. **Analytics, Insights, Forecasting & Notifications Backend:**
   - Date-filtered real SQL aggregations (`today`, `last_7d`, `last_30d`, `this_month`, `previous_month`, `custom`), excluding `cancelled` orders from revenue, CSV export (safe formula-injection escaping!).
   - Deterministic rule-based + optional AI-explained **Business Insights** storing exact supporting metrics & date range, with dismiss/useful actions.
   - Transparent statistical **Stock Forecasting** (moving average daily velocity & days-of-cover estimate, clearly labelled as estimates with insufficient-data notices).
   - Real backend-generated **Notifications** (low stock, out of stock, new enquiry, new order, order status, insights) with unread count & mark-read/dismiss.
4. **AI Provider Abstraction, Assistant, Marketing Generator & Festival Calendar Backend:**
   - `LLMProvider` interface (`GeminiProvider`, `OpenAIProvider`, `UnconfiguredProvider`), server-side env keys only, `httpx` timeout, error handling, prompt-injection delimiters, PII minimization (never sends customer phone/email/address to AI!), per-business rate limit & monthly usage quota tracking (`ai_usage_logs`).
   - Isolated prompt templates in `backend/app/prompts/`.
   - Saved drafts, edit, regenerate, delete, campaigns.
   - Admin-editable `festival_calendar_entries` (seeded without fabricating exact lunar dates — clearly marked as configurable placeholder dates where lunar calendars vary!).
5. **Super Admin Usage API:**
   - Strictly `require_super_admin`: aggregate business counts, AI request/failure counts, generated marketing drafts, inventory movement count, platform health (no private customer PII exposed).
6. **Frontend Routes (LocalLift Brand `#2455D6` / `#14213D` / `#FFFFFF` / `#F5F7FC`, EN/MR/HI):**
   - `/dashboard/inventory` & `/dashboard/inventory/forecast`
   - `/dashboard/analytics` (custom lightweight accessible SVG line/bar charts + CSV export)
   - `/dashboard/insights`
   - `/dashboard/ai-assistant`
   - `/dashboard/marketing` (social/product content generator + drafts + festival calendar)
   - `/dashboard/notifications`
   - `/admin` (Super Admin overview)
   - Updated `DashboardShell` navigation + live unread notification badge.
7. **Automated Testing & Verification:**
   - New `backend/tests/test_phase4_intelligence.py` using mocked AI providers (zero paid API calls required).
   - Run `pytest -v`, `npm run typecheck`, `npm run build`, and HTTP 200 smoke tests.
8. **Documentation & Final Report:**
   - Update existing docs + create `docs/progress-phase-4.md`.
