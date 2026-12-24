# LocalLift — Monitoring, Logging & Alerting Guide

**Status:** Backend structured logging, request ID correlation, and health endpoints are **Completed and verified** locally. External uptime monitors and Sentry DSN wiring are **Awaiting user credentials / staging deployment**.

---

## 1. Built-In Observability (Active Now)
- **API & DB Health Probe:** `GET /api/v1/health` returns `status`, `environment`, UTC `timestamp`, `database.status` (`connected` | `not_configured` | `unreachable`), `ai_provider` readiness, and `storage_provider` — without leaking credentials or stack traces.
- **Correlation IDs:** Every request emits `X-Request-Id` on both HTTP response headers and structured JSON error envelopes (`error.request_id`).
- **Structured Request Logs:** `backend/app/main.py` logs `http_request method=... path=... status=... duration_ms=... request_id=...` without request bodies, passwords, tokens, cookies, or payment secrets.
- **Unhandled Errors:** Caught globally, logged with exception class & traceback server-side only; clients receive generic `INTERNAL_SERVER_ERROR` + `request_id`.

## 2. Recommended External Monitoring (Configure After Staging Deploy)
| Signal | Tool | Setup |
| --- | --- | --- |
| **API Uptime** | Render Health Check + UptimeRobot / Better Stack | Poll `https://api-staging.locallift.in/api/v1/health` every 5 min; alert on non-200 or `database.status != "connected"` |
| **Frontend Uptime** | UptimeRobot / Vercel Monitoring | Poll `https://staging.locallift.in/` and `/demo` every 5 min |
| **Error Tracking** | Sentry (`sentry-sdk[fastapi]` + `@sentry/nextjs`) | Add only after user approves & supplies DSNs; scrub `authorization`, `cookie`, `x-csrf-token`, `password`, and customer PII via `before_send` |
| **Database Metrics** | Neon / Render Postgres Dashboard | Alert on >80% storage, >70% connection pool usage, or slow queries |
| **Deployment Alerts** | GitHub Actions + Render/Vercel Slack/Email notifications | Notify on CI failure or deploy rollback |

## 3. Alert Destinations & Severity
- **Critical (immediate email/SMS):** `/api/v1/health` down >2 min, `database.status == "unreachable"`, Razorpay webhook signature spike, repeated `500`s.
- **Warning (daily digest):** Elevated `429` rate limits, AI provider `502`/`503` errors, low disk/DB space >75%.

## 4. Logging Privacy Rules
- Never log `Authorization`, `Cookie`, `JWT_SECRET_KEY`, `DATABASE_URL`, `RAZORPAY_KEY_SECRET`, passwords, or raw customer phone/email payloads.
