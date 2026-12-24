# LocalLift — Software Requirements Specification (SRS)

**Version:** 1.0 (Phase 0 Baseline)  
**Date:** 24 December 2026  
**Product:** LocalLift — *From Local Business to Digital Brand.*  
**Target Market:** India (initial pilot focus: Maharashtra)  
**Languages:** English (`en`), Marathi (`mr`), Hindi (`hi`)

---

## 1. Purpose & Vision

LocalLift is an AI-powered Small Business Growth and Management SaaS designed to help local Indian businesses—kirana stores, clothing boutiques, home-based food makers, spice/masala manufacturers, micro-manufacturers, wholesalers, salons, women-led enterprises, freelancers, and SMEs—establish a professional digital storefront, manage enquiries and orders, organise customers, and generate localized marketing content without technical expertise.

### Core Problems Addressed
- No professional standalone website or custom storefront URL.
- Over-reliance on manual WhatsApp/Instagram chats with lost enquiries.
- No structured, searchable digital product catalogue.
- Lack of customer relationship tracking, notes, and follow-up reminders.
- No visibility into storefront visits, enquiries, orders, or low-stock items.
- Limited time or skill for Marathi/Hindi/English digital marketing.
- Existing ERP/CRM suites are too complex or costly for micro-merchants.

---

## 2. Market & Competitor Research Summary

| Category | Key Players | Strengths | Gaps LocalLift Targets |
| --- | --- | --- | --- |
| Digital Storefronts | Dukaan, Bikayi, Shopify | Fast catalog setup, payment integrations | Limited CRM depth, weak regional AI marketing, higher recurring cost for micro-shops |
| Ledger & Billing | Khatabook, OkCredit, Vyapar | Strong *khata* / GST billing familiarity | Not built as a customer-facing brand storefront or marketing assistant |
| Enterprise Suites | Zoho (CRM, Bigin, Books) | Comprehensive automation & compliance | Steep learning curve and setup overhead for smartphone-first owners |
| Telephony CRMs | TeleCRM, Kylas, Runo | Lead calling & WhatsApp inbox | Expensive for solo shops, missing storefront + catalog layer |

**LocalLift Positioning:** Combine a **public SEO-ready digital storefront**, **simple CRM + enquiry/order tracker**, **inventory + manual invoice builder**, and a **Marathi/Hindi/English AI Business Assistant** in one mobile-first, affordable workspace starting at ₹0.

---

## 3. User Roles & RBAC

| Role | Code | Scope | Key Permissions |
| --- | --- | --- | --- |
| Platform Super Admin | `super_admin` | Platform-wide | Manage businesses (activate/suspend), plans, categories, AI usage logs, support tickets, error/platform analytics |
| Business Owner | `owner` | Own tenant (`business_id`) | Full control over business profile, storefront, products, inventory, customers, enquiries, orders, invoices, staff, AI assistant, analytics, subscription, support tickets |
| Business Staff | `staff` | Assigned tenant (`business_id`) | Manage products, stock, customers, enquiries, orders, and invoices per assigned permissions; cannot delete business, manage billing, or access Super Admin |
| Customer / Public Visitor | `public` | Public storefront routes | View published storefronts and products, submit enquiries, open WhatsApp click-to-chat links without registration |

**Strict Isolation Rule:** Every tenant-scoped API query MUST enforce `business_id` membership derived from the authenticated user's verified session/membership record—never blindly trusting a client-supplied `business_id`.

---

## 4. Functional Requirements

### FR-1: Public Marketing Website
- Required pages: Home, About Us, Features, How It Works, Pricing, Business Categories, Contact Us, FAQ, Blog/Resources, Login, Register, Privacy Policy, Terms & Conditions.
- Homepage must present hero with **Start Free** and **Explore Features** CTAs, dashboard preview, problems & solutions, core features, 3-step workflow, supported business categories, clearly labelled testimonial placeholders (no fabricated statistics or reviews), pricing experiments, FAQ, CTA, and footer.

### FR-2: Authentication, Sessions & Onboarding
- Owner registration, login, logout, email verification, password reset.
- Password hashing via Argon2id / bcrypt (using `pwdlib` or `argon2-cffi` / `bcrypt`).
- Short-lived JWT access token + rotated refresh token stored in `HttpOnly`, `Secure` (prod), `SameSite=Lax` cookies.
- Profile management, preferred UI language (`en`/`mr`/`hi`), business creation & settings.

### FR-3: Business Dashboard
- Real database-backed KPIs: total enquiries, total products, total orders, pending orders, customer count, storefront visits, monthly performance charts, recent activity, quick actions, notifications.
- Clear empty states guiding new owners to add their first product or share their storefront link.

### FR-4: Digital Storefront Builder
- Public route: `/store/[slug]` (e.g., `locallift.in/store/kalyan-mirchi-masale`).
- Editable profile: business name, logo, cover image, description, contact info, address, category, operating hours, social links, WhatsApp number, photo gallery, SEO toggle (`is_indexed`).
- Publicly accessible without login; includes category filters, product detail view, enquiry form, WhatsApp click-to-chat, Open Graph metadata, canonical URL, structured data (`LocalBusiness`/`Product`), sitemap inclusion when indexed.

### FR-5: Product Catalogue Management
- CRUD with image upload validation (MIME, extension, size limit, Cloudinary or secure local storage driver in dev).
- Fields: ID, name, description, category, price, discount price, SKU, stock quantity, low-stock threshold, image URL(s), availability status, featured flag, business ID.
- Search, category filter, availability filter, pagination, plan limit enforcement.

### FR-6: Customer Management (CRM)
- CRUD with name, phone, email, city, source, enquiry date, notes, category/tag, follow-up reminder, marketing consent flag (`consent_marketing`, `consent_timestamp`).
- Customer enquiry & order history view.
- Explicit DPDP consent gating before any marketing outreach.

### FR-7: Enquiry & Order Management
- Public storefront enquiries flow into tenant's Enquiry queue and optionally link/create Customer records.
- Manual & enquiry-based orders with statuses: `new`, `confirmed`, `processing`, `ready`, `completed`, `cancelled`.
- No fake online payment claims—payments marked verified only with confirmed gateway webhooks.

### FR-8: AI Business Assistant
- Provider-independent service interface supporting Gemini API / OpenAI API via environment variables (with graceful disabled/unconfigured notice when no key is present).
- Separate versioned prompt templates for:
  1. Marketing Content Generator (Instagram, WhatsApp, Facebook, ads, intros)
  2. Product Description Generator (must not invent ingredients/certifications/health claims)
  3. Festival Marketing Assistant (Diwali, Ganesh Chaturthi, Holi, Eid, Gudi Padwa, Independence Day, etc.)
  4. Business Improvement Suggestions (clearly distinguishing factual DB metrics vs. AI suggestions)
  5. Translation Assistant (EN ↔ MR ↔ HI)
- Editable approval workflow before copying/publishing.
- Prompt-injection safeguards, rate limits, usage logging, PII minimization (no customer PII sent without explicit consent).

### FR-9: WhatsApp Integration
- Phase 1: Official `https://wa.me/` click-to-chat links for storefront enquiries, pre-filled product/order messages, contact button, and owner follow-up templates.
- Future: Official WhatsApp Business Cloud API only after business authorization. No unofficial automation.

### FR-10: Analytics, Inventory & Invoices
- **Analytics:** Storefront visitors, product views, enquiries, orders, measurable conversion rate, popular products, monthly trends, recorded transaction totals (clearly distinguished from estimates). Date filters: Today, 7d, 30d, 90d, Custom.
- **Inventory:** Quantity tracking, non-negative stock constraint, low-stock threshold alerts, out-of-stock indicators, immutable stock movement history (`inventory_transactions`).
- **Invoices:** Sequential invoice numbers per tenant, business & customer details, line items, qty, price, discount, optional configurable GST fields, printable PDF export. Explicit disclaimer that statutory GST compliance requires professional verification.

### FR-11: Multilingual (i18n) System
- Full UI translation across English, Marathi, and Hindi (navigation, forms, dashboard labels, notifications, AI language selector).
- Proper Devanagari rendering via `Noto Sans Devanagari` paired with `Inter` / `Plus Jakarta Sans`.
- Language preference persisted in user profile & local cookie/storage.

### FR-12: Subscriptions, Super Admin & Support
- Proposed pricing tiers (experiments): Free (₹0), Starter (₹199/mo), Growth (₹499/mo), Pro (₹999/mo).
- Plan limits, usage tracking, upgrade/downgrade architecture, billing history placeholder. Paid checkout stays inactive until gateway credentials & webhook verification are configured.
- Super Admin console (`/admin`) strictly restricted to `super_admin`.
- Support tickets (`open`, `in_progress`, `resolved`, `closed`) with categories, tenant history, and admin responses.

---

## 5. Non-Functional Requirements

| Attribute | Target |
| --- | --- |
| **Security** | Tenant isolation, RBAC, parameterized ORM queries, CSRF/CORS protection, rate limiting, strict upload validation, audit logs, zero hardcoded secrets |
| **Privacy (DPDP Act)** | Minimal data collection, purpose limitation, marketing consent tracking, account export/deletion path design |
| **Performance** | Fast mobile LCP on 4G Indian networks, paginated API endpoints, DB indexes on tenant & filter keys |
| **Accessibility** | WCAG AA contrast, semantic HTML, keyboard navigation, accessible form labels & errors, Devanagari readability |
| **Maintainability** | Modular feature-sliced frontend, layered FastAPI backend, Alembic migrations, OpenAPI docs, automated tests |
| **Honesty & Trust** | Zero fabricated stats, reviews, payment confirmations, or statutory compliance claims |

---

## 6. Key User Journeys

1. **Owner Onboarding Journey:** Land on Home → Click *Start Free* → Register account → Verify email (logged in dev / SMTP in prod) → Create Business (name, category, WhatsApp, slug) → Land on empty Dashboard with Quick Setup checklist → Add first product → Preview & share `/store/<slug>`.
2. **Customer Discovery & Enquiry Journey:** Open `/store/<slug>` from WhatsApp/Google → Browse categories → View product detail → Submit enquiry form OR click WhatsApp button with pre-filled message → Owner receives notification & enquiry appears in CRM.
3. **AI Marketing Journey:** Owner opens AI Assistant → Picks Marathi (`mr`) & Festival (*Diwali*) → Selects product → AI generates draft (labeled as AI-generated) → Owner edits & approves → Copies to WhatsApp/Instagram.
4. **Order to Invoice Journey:** Owner converts enquiry into Order → Updates status (`new` → `confirmed` → `completed`) → Stock deducts automatically with `inventory_transactions` log → Owner generates PDF invoice.
5. **Super Admin Journey:** Admin logs in → Reviews platform usage, AI token/request counts, pending support tickets → Suspends abusive storefront or updates business categories.

---

## 7. Phase 3 Implementation Status
- **Implemented & Automated-Test Verified:** Product Catalogue CRUD + image uploads, Public SEO storefront (`/store/[slug]`, `sitemap.xml`, `robots.txt`), Customer CRM + DPDP consent/anonymisation, Enquiries (+ spam/duplicate protection + order conversion), Manual Orders (backend price calculation & snapshots, no fake online payments), Live Dashboard KPIs, WhatsApp click-to-chat (`wa.me`), and EN/MR/HI UI labels for dashboard & storefront.
- **Pending:** Live PostgreSQL verification (`DATABASE_URL`), Cloudinary credentials, custom domain DNS verification, online payments, and Phase 4 AI Assistant.
