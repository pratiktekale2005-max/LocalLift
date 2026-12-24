# LocalLift — System Architecture

**Date:** 24 December 2026  
**Architecture Style:** Modular Monolith (Decoupled Next.js Frontend + FastAPI REST Backend + Managed PostgreSQL)

---

## 1. High-Level Architecture Diagram

```mermaid
flowchart LR
    subgraph Clients["Clients (Mobile-First)"]
        Customer["Customer / Public Browser"]
        Owner["Business Owner / Staff"]
        Admin["Platform Super Admin"]
    end

    subgraph Edge["Frontend (Vercel)"]
        Next["Next.js 16 + React 19 + TS + Tailwind v4"]
        StoreSSR["Public Storefront SSR/SEO (/store/[slug])"]
        AppUI["Dashboard / AI / Admin UI"]
        I18N["i18n Provider (EN / MR / HI)"]
    end

    subgraph API["Backend (Render)"]
        FastAPI["FastAPI REST API (/api/*)"]
        Auth["Auth + JWT + Refresh + RBAC"]
        Services["Domain Services (Tenant-Isolated)"]
        AISvc["Provider-Agnostic AI Service"]
        StorageSvc["Storage Adapter (Local / Cloudinary)"]
    end

    subgraph Data["Data & External Services"]
        PG[("PostgreSQL 17/18/19")]
        Cloud["Cloudinary Object Storage"]
        LLM["Gemini API / OpenAI API"]
        SMTP["Email Service (Verification / Reset)"]
        WA["WhatsApp Click-to-Chat (wa.me)"]
    end

    Customer --> StoreSSR
    Owner --> AppUI
    Admin --> AppUI
    Next --> I18N
    StoreSSR -->|"Public read API"| FastAPI
    AppUI -->|"HTTPS + Credentials"| FastAPI
    FastAPI --> Auth
    Auth --> Services
    Services --> PG
    Services --> AISvc
    AISvc --> LLM
    Services --> StorageSvc
    StorageSvc --> Cloud
    Services --> SMTP
    StoreSSR --> WA
```

---

## 2. Verified Technology Stack (December 2026)

| Layer | Technology | Target Version | Notes |
| --- | --- | --- | --- |
| **Frontend Framework** | Next.js (App Router) | `16.x` (pinned in `package.json`) | Native Turbopack dev server, SSR metadata for SEO storefronts |
| **UI Library** | React / React DOM | `19.x` | Modern Server & Client Components |
| **Language** | TypeScript | `5.x` | Strict mode enabled |
| **Styling** | Tailwind CSS + PostCSS | `4.x` (`@tailwindcss/postcss`) | CSS-first `@theme` design tokens |
| **Icons** | `lucide-react` | Latest compatible | Consistent lightweight icons |
| **Forms & Validation** | `react-hook-form` + `zod` | Latest compatible | Client-side validation mirroring backend Pydantic |
| **Backend Framework** | FastAPI | `0.115+` / latest stable (compat w/ Py 3.11) | REST API, automatic Swagger/OpenAPI at `/docs` |
| **ORM & Migrations** | SQLAlchemy `2.x` + Alembic | SQLAlchemy `2.x` (2.1+ requires Py 3.11+), Alembic `1.14+` | Typed `Mapped[]` models, reproducible migrations |
| **Validation & Config** | Pydantic V2 + `pydantic-settings` | `2.x` | Strict env & request/response schemas |
| **Database** | PostgreSQL (Prod) / SQLite (optional quick unit test only) | PostgreSQL `18` / `19` (Render) | Use PostgreSQL for dev/staging/prod parity |
| **DB Driver** | `psycopg[binary]` (psycopg3) | `3.x` | Recommended default driver for SQLAlchemy 2.1 |
| **Auth & Crypto** | `PyJWT` + `argon2-cffi` (or `pwdlib[argon2]`) | Latest stable | Strong hashing + signed short-lived JWTs |
| **AI Provider Layer** | Abstracted `AIProvider` (`Gemini` / `OpenAI`) | Env-configured | Zero hardcoded keys; prompt templates stored in `app/prompts/` |
| **Runtime (Local Verified)** | Node `v24.18.0`, npm `12.0.1`, Python `3.11.9`, Git `2.55.0` | Verified on Windows 11 | Python 3.11.9 satisfies SQLAlchemy 2.1+ minimum |

> [!NOTE]
> **Local Database Status:** PostgreSQL (`psql`) and Docker are not yet installed on this machine. The backend is configured via `DATABASE_URL` to use **PostgreSQL** (`postgresql+psycopg://...`) in production and local Postgres once installed, and gracefully reports DB connectivity status on `/api/health` without crashing the server startup during Day 1 setup.

---

## 3. Repository Structure

```text
LocalLift/
├── frontend/
│   ├── app/
│   │   ├── (marketing)/          # Public site: Home, About, Features, Pricing, etc.
│   │   ├── (auth)/               # Login, Register, Reset Password
│   │   ├── (dashboard)/          # Authenticated tenant dashboard & modules
│   │   ├── (admin)/              # Platform Super Admin console
│   │   ├── store/[slug]/         # Public SEO-ready digital storefront
│   │   ├── globals.css           # Tailwind v4 @theme tokens + Devanagari font rules
│   │   └── layout.tsx            # Root layout (Inter + Noto Sans Devanagari + Metadata)
│   ├── components/
│   │   ├── ui/                   # Reusable primitives (Button, Card, Input, Badge, etc.)
│   │   ├── layout/               # Navbar, Footer, Sidebar, LanguageSwitcher
│   │   └── dashboard/            # Dashboard preview / chart / KPI components
│   ├── features/                 # Domain-grouped feature modules (auth, products, crm, ai...)
│   ├── hooks/                    # Shared React hooks (useAuth, useLanguage...)
│   ├── lib/                      # API client, i18n dictionary loader, utils, validators
│   └── public/                   # Static assets, manifest, brand marks
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/               # Versioned REST routers (health, auth, businesses, ...)
│   │   ├── core/                 # Settings, security, database session, logging, exceptions
│   │   ├── models/               # SQLAlchemy 2.x ORM models
│   │   ├── schemas/              # Pydantic V2 request/response schemas
│   │   ├── services/             # Business logic, AI abstraction, storage adapter
│   │   ├── prompts/              # Versioned AI prompt templates (isolated from code)
│   │   ├── utils/                # Pagination, slugging, sanitizers, formatters
│   │   └── main.py               # FastAPI app factory, CORS, middleware, routers
│   ├── migrations/               # Alembic migration environment & versions
│   └── tests/                    # pytest unit & API integration tests
├── docs/                         # SRS, architecture, database, api, security, roadmap, UI
├── .env.example                  # Documented environment variable template (no secrets)
├── .gitignore
└── README.md
```

---

## 4. Multi-Tenancy & Data Isolation Strategy

- **Model:** Shared database, shared schema with mandatory `business_id` foreign key on every tenant-owned table.
- **Enforcement:**
  1. Every authenticated request resolves `current_user` from the JWT access token.
  2. Tenant-scoped routes resolve active membership from `business_members` verifying `(user_id, business_id, is_active=True)` and role permissions.
  3. All repository/service queries explicitly filter by `Model.business_id == current_business.id`.
  4. Automated tests in Phase 7 explicitly verify cross-tenant read/update/delete attempts return `403`/`404`.
  5. Optional future defense-in-depth: PostgreSQL Row-Level Security (RLS) policies keyed to `app.current_business_id`.

---

## 5. Authentication & Session Flow

```mermaid
sequenceDiagram
    participant U as Browser (Next.js)
    participant API as FastAPI Backend
    participant DB as PostgreSQL

    U->>API: POST /api/v1/auth/login (email, password)
    API->>DB: Fetch user & verify Argon2 hash
    API->>DB: Persist hashed refresh token session
    API-->>U: Set-Cookie access_token & refresh_token (HttpOnly, SameSite=Lax)
    U->>API: GET /api/v1/businesses/current (cookie attached)
    API->>API: Verify JWT + extract user_id & role
    API->>DB: Query scoped by business_members
    API-->>U: 200 JSON Response
    U->>API: POST /api/v1/auth/refresh (on 401 expiry)
    API->>DB: Validate & rotate refresh token
    API-->>U: New HttpOnly access + refresh cookies
```

---

## 6. AI Service Architecture (Provider-Independent)

- `AIService` defines task methods (`generate_marketing_copy`, `generate_product_description`, `generate_festival_campaign`, `analyze_business_insights`, `translate_content`).
- Concrete providers implement `LLMProvider.complete(system_prompt, user_prompt, max_tokens, temperature)`:
  - `GeminiProvider` (when `AI_PROVIDER=gemini` and `GEMINI_API_KEY` is configured)
  - `OpenAIProvider` (when `AI_PROVIDER=openai` and `OPENAI_API_KEY` is configured)
  - `UnconfiguredProvider` (returns a clear `503 Service Unavailable` with actionable setup info—never fabricates fake AI output!)
- Prompt templates live under `backend/app/prompts/` with strict delimiters to mitigate prompt injection.
- Every call logs provider, model, token estimate, latency, user/business ID, and outcome to `ai_usage_logs` for plan-limit enforcement and Super Admin monitoring.

---

## 7. Multilingual Architecture (`en` / `mr` / `hi`)

- Root layout loads `Inter` and `Noto Sans Devanagari` via `next/font/google` so Marathi and Hindi glyphs render crisply across Android, iOS, and desktop.
- Translation dictionaries are modular JSON/TS maps under `frontend/lib/i18n/` keyed by locale (`en`, `mr`, `hi`) with typed keys and automatic English fallback for missing strings.
- User preference is synced to `users.preferred_language` once authenticated and cached in a cookie for SSR consistency.

---

## 8. Deployment Topology

| Component | Platform | Configuration Highlights |
| --- | --- | --- |
| Frontend | Vercel | `NEXT_PUBLIC_API_URL`, automatic HTTPS, preview deploys from GitHub |
| Backend | Render (Web Service) | Gunicorn/Uvicorn workers, `alembic upgrade head` pre-deploy command, health check `/api/v1/health` |
| Database | Render Managed PostgreSQL | Automated backups, TLS connection string (`sslmode=require`), connection pooling |
| Media Storage | Cloudinary | Signed uploads, server-side MIME & size validation, CDN optimization |
| CI / Source Control | GitHub | Branch protection, lint/typecheck/test checks before merge, secret scanning |

---

## 9. Phase 3 Architecture Extensions
- **Shared Dashboard Shell (`frontend/components/dashboard/dashboard-shell.tsx`):** Unified auth-protected layout with mobile drawer across Overview, Products, Customers, Enquiries, Orders, Storefront Builder, and Business Settings.
- **Dynamic SSR Storefront (`frontend/app/store/[slug]/page.tsx`):** Server-rendered SEO & Open Graph metadata backed by public-only API projection (`/api/v1/storefront/public/{slug}`), plus dynamic `app/sitemap.ts` and `app/robots.ts`.
- **Storage Abstraction (`backend/app/services/storage.py`):** Unified magic-byte validated local adapter for logos (2 MB) and product images (3 MB), isolated behind `STORAGE_PROVIDER` for future Cloudinary integration.
- **WhatsApp Utility (`app/utils/whatsapp.py` & `lib/whatsapp.ts`):** Standardized phone normalization and URL-encoded `wa.me` click-to-chat links (zero unofficial automation).
