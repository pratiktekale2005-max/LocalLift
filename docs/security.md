# LocalLift — Security & Privacy Checklist

**Compliance Orientation:** Indian Digital Personal Data Protection (DPDP) Act & OWASP ASVS Baseline

---

## 1. Security Controls Matrix

| Control | Design / Implementation | Phase |
| --- | --- | --- |
| Password Hashing | Argon2id (`pwdlib` / `argon2-cffi`); never plaintext or weak hashes | Phase 2 |
| Session Tokens | Short-lived JWT access token + opaque rotated refresh token (SHA-256 hashed in DB) in `HttpOnly`, `SameSite=Lax`, `Secure` (prod) cookies | Phase 2 |
| Role-Based Access Control | Strict guards distinguishing `super_admin`, `owner`, `staff`, and `public` | Phase 2 & 6 |
| Tenant Data Isolation | Every query scoped by verified `business_id` from membership lookup; cross-tenant probes return `404` | Phase 2–7 |
| Input Validation | Pydantic V2 on backend + Zod on frontend; allow-listed sort/filter keys | All |
| SQL Injection Prevention | SQLAlchemy 2.x parameterized queries only; zero raw concatenated SQL | All |
| XSS Prevention | React JSX auto-escaping; strict sanitization for any rich/user HTML; Content Security Policy headers | Phase 3 & 7 |
| CSRF Protection | `SameSite=Lax` cookies + `Origin`/`Referer` verification on state-changing routes + strict CORS allow-list | Phase 2 & 7 |
| File Upload Safety | Extension & magic-byte MIME validation, max file size limit, random storage keys, no executable uploads | Phase 3 |
| Rate Limiting | Per-IP and per-user/business limits on auth, public enquiries, and AI endpoints | Phase 2 & 4 |
| AI Security | Isolated prompt templates, input delimiting against prompt injection, no system-prompt/key disclosure, no customer PII without consent, usage caps | Phase 4 |
| Secrets Management | Environment variables only; `.env` git-ignored; `.env.example` contains empty/placeholder values only | Phase 1+ |
| Error Handling | Generic client-safe error envelopes; stack traces & DB errors stay in server logs only | Phase 1+ |
| Audit Logging | Immutable `audit_logs` for auth events, staff changes, order/invoice updates, and admin actions | Phase 2–6 |
| Backups & TLS | Managed PostgreSQL TLS + automated daily backups on Render; HTTPS enforced on Vercel & Render | Phase 8 |

---

## 2. DPDP Act Privacy Principles

1. **Data Minimization:** Collect only fields needed for storefronts, enquiries, orders, and invoices.
2. **Consent Tracking:** Store `consent_marketing` and `consent_timestamp` before sending promotional outreach.
3. **Public vs Private Separation:** Public storefronts expose only business-approved fields (`is_public=True`), never owner email, staff list, customer CRM, or analytics.
4. **Right to Correction / Erasure:** Owners can edit or delete customer records; account deletion flow scheduled in Phase 6/7.
5. **No Unverified Payment / Compliance Claims:** Manual/cash order tracking is clearly labeled; GST invoice outputs carry a professional-verification notice.

---

## 3. Environment Secret Hygiene

- Never commit `.env`, `.env.local`, API keys, JWT secrets, or Cloudinary credentials.
- Generate production `JWT_SECRET_KEY` with at least 256 bits of entropy (`python -c "import secrets; print(secrets.token_urlsafe(48))"`).
- Rotate credentials immediately if accidentally exposed.

---

## 4. Phase 3 Security Controls Verified (Automated Tests)

- **Tenant Isolation:** Verified `404` on cross-tenant reads/deletes for products, customers, enquiries, orders, and business records.
- **RBAC:** Staff can read products but receive `403` when attempting to modify `storefront/settings` or business profile settings.
- **Server-Side Order Integrity:** Order subtotals/totals are computed strictly from DB product prices; snapshot values stay immutable after product price updates; `draft` and `out_of_stock` items are rejected.
- **Public Enquiry Abuse Controls:** Honeypot field (`website`), 5-minute SHA-256 duplicate fingerprint rejection (`409`), and per-IP/slug rate limiting.
- **Upload Validation:** Magic-byte signature checks (PNG/JPEG/WebP), max size limit (2 MB logos / 3 MB products), random UUID filenames, and path traversal checks.
- **DPDP Alignment:** Customer consent grant/withdrawal timestamps (`customer_consents`) and PII anonymisation (`/customers/{id}/anonymise`).
