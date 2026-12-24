# LocalLift — Phase 7 Security Audit

- **Secrets Scan:** Automated scan across `backend/app` and `frontend/` found **zero** hardcoded API keys, private keys, or live Razorpay/Gemini/OpenAI tokens.
- **Dependency Audit (`npm audit`):** **`found 0 vulnerabilities`** (high-severity `zod < 4.6.6` fixed in Phase 2 by upgrading to `^4.6.7`).
- **Authentication & Sessions:** Argon2id password hashing (`pwdlib`), `HttpOnly` `SameSite=Lax` cookies (`Secure` auto-enabled in staging/production), refresh token rotation with replay detection revoking all active sessions.
- **CSRF & CORS:** Double-submit `ll_csrf_token` + `X-CSRF-Token` validation and `Origin`/`Referer` allow-list checks on cookie-authenticated mutations.
- **HTTP Security Headers (Added Phase 7):** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`, `Strict-Transport-Security` in production, and `X-Request-Id` correlation header.
- **Authorization & Isolation:** Tenant isolation enforced server-side (`404` on cross-tenant ID probes); owner/staff/super_admin RBAC verified by pytest; admin internal support notes stripped from tenant responses.
- **Privacy & AI Safety:** Customer PII excluded from public storefronts and AI prompt contexts; prompt injection mitigated with `<business_data>` delimiters; payment webhooks verify HMAC-SHA256 signatures idempotently; PWA service worker strictly bypasses `/api/*`, `/dashboard`, `/admin`, `/onboarding`, `/login`, `/register`.
- **Upload Safety:** Magic-byte verification for PNG/JPEG/WebP, size limits (2 MB logo / 3 MB product), UUID filenames, path-traversal checks.
