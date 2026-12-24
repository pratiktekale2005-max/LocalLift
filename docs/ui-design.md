# LocalLift — UI/UX Design System & Wireframe Spec

**Brand:** LocalLift — *From Local Business to Digital Brand.*  
**Design Direction:** Clean, trustworthy, mobile-first SaaS built for Indian SMB owners with basic smartphone familiarity.

---

## 1. Brand Palette & Tokens

| Token | Hex | Usage |
| --- | --- | --- |
| Primary (`brand-primary`) | `#2455D6` | Primary CTAs, active nav, links, key charts |
| Primary Hover | `#1D44B0` | Hover/active interactive states |
| Secondary (`brand-navy`) | `#14213D` | Headings, footer, high-contrast surfaces, dark accents |
| Background (`surface`) | `#FFFFFF` | Main page background, elevated cards |
| Soft Surface (`surface-muted`) | `#F5F7FC` | Alternating homepage bands, dashboard canvas, empty states |
| Border (`border-subtle`) | `#E2E8F0` | Card edges, dividers, form inputs |
| Text Primary | `#14213D` | Primary copy & numbers |
| Text Secondary | `#475569` | Descriptions, helper text, subtitles |
| Success | `#15803D` / `#DCFCE7` | Completed orders, in-stock, verified states |
| Warning | `#B45309` / `#FEF3C7` | Low stock, pending enquiries, preview notices |
| Error | `#B91C1C` / `#FEE2E2` | Out of stock, cancelled, validation errors |

---

## 2. Typography

- **Latin UI Font:** `Inter` (`400`, `500`, `600`, `700`) via `next/font/google`
- **Devanagari (Marathi & Hindi):** `Noto Sans Devanagari` (`400`, `500`, `600`, `700`) via `next/font/google`
- **Fallback Chain:** `var(--font-inter), var(--font-devanagari), system-ui, sans-serif`
- Generous line-height (`1.6`) for Devanagari *matras* and mobile readability.

---

## 3. Homepage Wireframe Structure (`/`)

1. **Sticky Top Navbar:** LocalLift logo mark · Links (`Features`, `How It Works`, `Categories`, `Pricing`, `FAQ`) · Language Switcher (`EN | मराठी | हिंदी`) · `Login` · `Start Free` button. Mobile hamburger menu.
2. **Hero Section:** Crisp headline + value proposition tailored to Indian local businesses · `Start Free` & `Explore Features` CTAs · Reassuring micro-copy (no credit card required, works in English/Marathi/Hindi) · Clean **interactive Dashboard Preview frame** clearly labelled as an illustrative UI preview.
3. **Problem → Solution Split:** Side-by-side cards comparing everyday challenges (WhatsApp chaos, no website, manual notes) with LocalLift workflows.
4. **Core Features Grid (6 cards):** Digital Storefront Builder · Product Catalogue · Simple CRM & Enquiries · Order & Stock Tracking · AI Marketing Assistant (EN/MR/HI) · WhatsApp Click-to-Chat & Invoices.
5. **How It Works (3 steps):** `1. Create your account & shop` → `2. Add products & storefront details` → `3. Share your link & grow with AI`.
6. **Supported Business Categories:** Clean chips/cards for Kirana, Clothing & Fashion, Home Food, Spices & Masala, Small Manufacturers, Wholesalers, Beauty Salons, Women-Led Businesses, Freelancers, SMEs.
7. **Testimonials (Placeholder Section):** Clearly labelled *"Pilot Partner Stories — Coming Soon"* cards so zero fabricated testimonials appear.
8. **Pricing Plans (Experiments):** 4-column responsive table/cards for **Free (₹0)**, **Starter (₹199)**, **Growth (₹499)**, **Pro (₹999)** with explicit note: *"Proposed pricing plans for upcoming pilot release."*
9. **FAQ Accordion:** Simple answers about coding skills, Marathi/Hindi support, WhatsApp links, pricing, and data privacy.
10. **Final CTA Banner** (Deep Navy `#14213D`) → *Build your digital shop today.*
11. **Professional Footer:** Brand summary, Product links, Company/Legal links (About, Contact, Privacy Policy, Terms), Language note, copyright.

---

## 4. Business Dashboard Wireframe (`/dashboard`)

- **Shell:** Collapsible left sidebar on desktop + bottom/drawer navigation on mobile · Top bar with active business name, language toggle, search placeholder, quick `+ Add Product` button, notification bell.
- **Navigation Items:** Overview · Storefront · Products · Customers (CRM) · Enquiries · Orders · Inventory · Invoices · AI Assistant · Analytics · Billing · Support · Settings.
- **Overview Canvas (`#F5F7FC`):**
  - Clean welcome banner with live storefront link status (empty-state onboarding checklist when no business/products yet).
  - 4 primary KPI cards (Enquiries, Products, Orders, Customers) showing real DB values or `0` with helpful prompts.
  - Secondary KPI strip (Pending Orders, Storefront Visits, Low-Stock Alerts).
  - 2-column main area: **Monthly Performance Chart placeholder / empty state** (wired to real `/api/v1/analytics/dashboard` in Phase 3/5) + **Quick Actions** card.
  - **Recent Activity & Enquiries** panel with clean empty-state illustration & guidance.

---

## 5. UX & Responsive Principles

- **Mobile-first:** Tested at `360px` (Android), `390px` (iPhone), `768px` (tablet), `1280px` & `1440px` (desktop).
- **Touch targets:** Minimum `44px` height on primary mobile buttons and inputs.
- **Restraint:** Avoid busy gradients, heavy shadows, or distracting animations. Keep white space generous.
- **Honesty:** Any preview chart or mock storefront illustration on the marketing site or dashboard preview is explicitly labelled as *"Preview"* / *"Sample Layout"*.
