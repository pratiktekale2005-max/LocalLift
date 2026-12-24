# LocalLift

**From Local Business to Digital Brand.**

LocalLift is an AI-powered Small Business Growth and Management SaaS designed for Indian local businesses—starting with Maharashtra—in **English, Marathi, and Hindi**.

## Architecture

- **Frontend (`frontend/`)**: Next.js 16 (App Router) · React 19 · TypeScript · Tailwind CSS v4 · Lucide Icons · React Hook Form · Zod
- **Backend (`backend/`)**: Python 3.11+ · FastAPI · SQLAlchemy 2.x · Alembic · Pydantic V2 · psycopg3
- **Database**: PostgreSQL (managed on Render/Neon/Supabase in production)
- **AI Layer**: Provider-independent adapter (Gemini / OpenAI, configured via env vars)
- **Storage**: Local dev adapter / Cloudinary in production

## Documentation

- [Software Requirements Specification](docs/srs.md)
- [System Architecture](docs/architecture.md)
- [Database Design & ER Diagram](docs/database.md)
- [REST API Specification](docs/api.md)
- [Security & Privacy Checklist](docs/security.md)
- [UI/UX Design System & Wireframes](docs/ui-design.md)
- [Development Roadmap](docs/roadmap.md)
- [Phase 7 Audit](docs/phase-7-audit.md)
- [Phase 7 Progress Report](docs/progress-phase-7.md)
- [Phase 8 Deployment Plan](docs/phase-8-deployment-plan.md)
- [Phase 8 Progress Report](docs/progress-phase-8.md)
- [PostgreSQL Deployment Runbook](docs/postgresql-deployment.md)
- [Environment Variables Matrix](docs/environment-variables.md)
- [Monitoring & Alerting](docs/monitoring-and-alerting.md)
- [Disaster Recovery](docs/disaster-recovery-phase-8.md)
- [Staging Test Report](docs/staging-test-report.md)
- [Production Configuration Guide](docs/production-configuration.md)
- [PostgreSQL Backup & Restore](docs/backup-restore.md)

## Quick Start (Local Development)

### Prerequisites
- Node.js 20+ (verified on `v24.18.0`)
- Python 3.11+ (verified on `3.11.9`)
- PostgreSQL 16+ (or a managed PostgreSQL connection URL)

### 1. Environment Variables
Copy `.env.example` into:
- `backend/.env` (backend keys only)
- `frontend/.env.local` (`NEXT_PUBLIC_*` keys only)

### 2. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Open Swagger API docs at `http://localhost:8000/docs` and health status at `http://localhost:8000/api/v1/health`.

### 3. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000`.

### 4. Backend Tests
```powershell
cd backend
.\.venv\Scripts\pytest
```

## Current Status
**Phases 0–7 Code & Automated QA Complete (24 December 2026)** — Core SaaS platform, AI business assistant, analytics, inventory, invoicing & billing architecture, storefront builder & `/demo`, verified reviews, Marathi-first onboarding, PWA, support tickets, Super Admin management UI (38 Next.js routes), security headers, `X-Request-Id` correlation IDs, and SEO hardening are implemented and tested locally against SQLite + mocked external providers. **Pending before production deployment:** initialize Git, configure live PostgreSQL (`DATABASE_URL`), `JWT_SECRET_KEY`, and optional Gemini/OpenAI, Razorpay (test mode first), SMTP, and Cloudinary credentials (Phase 8). See [Phase 7 Progress Report](docs/progress-phase-7.md) and [Production Configuration Guide](docs/production-configuration.md).
