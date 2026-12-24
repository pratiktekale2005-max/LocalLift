# LocalLift — Staging End-to-End Test Report (Phase 8)

**Date:** 24 December 2026  
**Cloud Staging Environment Status:** **Awaiting user credentials / approval** (no cloud URLs provisioned yet).  
**Local Automated Equivalent:** SQLite + mocked external providers (`pytest -v` + Next.js production build).

---

## 20-Point Staging Workflow Matrix

| # | Workflow Step | Local Automated Status | Live Staging Status |
| --- | --- | --- | --- |
| 1 | Visit LocalLift homepage (`/`) | Completed and verified (Phase 3–7 builds) | Awaiting user approval (deploy) |
| 2 | Register a new business owner | Completed and verified (`test_phase2_auth_business.py`) | Awaiting user approval (deploy) |
| 3 | Marathi-first 10-step onboarding | Completed and verified (`test_phase6_customer_exp.py` + route 200) | Awaiting user approval (deploy) |
| 4 | Add products & upload validated images | Completed and verified (`test_phase3_core_platform.py`) | Awaiting Cloudinary adapter for prod |
| 5 | Customize storefront & draft preview | Completed and verified (`test_phase6_customer_exp.py`) | Awaiting user approval (deploy) |
| 6 | Publish storefront | Completed and verified (`test_phase6_customer_exp.py`) | Awaiting user approval (deploy) |
| 7 | Open public storefront (`/store/[slug]`) | Completed and verified (SEO/JSON-LD + API test) | Awaiting user approval (deploy) |
| 8 | Generate SVG QR code | Completed and verified (`test_phase6_customer_exp.py`) | Awaiting user approval (deploy) |
| 9 | Submit public enquiry | Completed and verified (`test_phase3_core_platform.py`) | Awaiting user approval (deploy) |
| 10 | Create order (backend price calc) | Completed and verified (`test_phase3_core_platform.py`) | Awaiting user approval (deploy) |
| 11 | Update order status | Completed and verified (`test_phase3_core_platform.py`) | Awaiting user approval (deploy) |
| 12 | Verify atomic inventory deduction & restore | Completed and verified (`test_phase4_intelligence.py`) | **Pending live PostgreSQL concurrency test** |
| 13 | Generate invoice & partial payment | Completed and verified (`test_phase5_billing.py`) | **Pending live PostgreSQL concurrency test** |
| 14 | Verify A4 PDF invoice generation | Completed and verified (`test_phase5_billing.py`) | Awaiting user approval (deploy) |
| 15 | Test subscription entitlements | Completed and verified (`test_phase5_billing.py`) | Awaiting user approval (deploy) |
| 16 | Test Razorpay sandbox checkout + webhook | Completed and verified (mocked HMAC tests) | **Awaiting user credentials (`rzp_test_...`)** |
| 17 | Generate & moderate verified review | Completed and verified (`test_phase6_customer_exp.py`) | Awaiting user approval (deploy) |
| 18 | Create support ticket + internal notes | Completed and verified (`test_phase6_customer_exp.py`) | Awaiting user approval (deploy) |
| 19 | Test Super Admin moderation UI (`/admin/*`) | Completed and verified (HTTP 200 smoke + API tests) | Awaiting user approval (deploy) |
| 20 | Test mobile PWA install & `/offline` | Implemented (`manifest.webmanifest`, `sw.js`, `/offline`) | Pending real Android/iOS device check on HTTPS |

## Additional Security & Failure Checks
- Login / logout / refresh rotation / replay detection: **Completed and verified** locally (`test_phase2_auth_business.py`).
- Tenant isolation (`404`) & unauthorized admin access (`403`): **Completed and verified** locally.
- AI provider unconfigured / failure graceful fallback: **Completed and verified** locally (`test_phase4_intelligence.py`).
- Startup validation blocking missing/weak secrets & `rzp_live_` in staging: **Completed and verified** locally (`test_phase8_deployment.py`).
- Live email verification / password reset SMTP delivery: **Blocked** (SMTP delivery adapter not yet wired in `email.py`; console dev hook only).
- Live PostgreSQL restart/reconnection & concurrent stock/invoice tests: **Awaiting user credentials** (PostgreSQL not provisioned).
