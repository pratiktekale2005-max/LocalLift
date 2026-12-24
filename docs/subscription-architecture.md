# LocalLift — SaaS Subscription Architecture

## 1. Lifecycle States
`trialing` | `active` | `past_due` | `cancelled` | `expired` | `pending`

## 2. Core Guarantees
1. **Free Default:** Every business without an active paid subscription resolves automatically to the configurable `free` plan.
2. **Server-Verified Activation:** A frontend redirect to a success URL **never** activates a paid plan. Activation requires a verified Razorpay checkout HMAC signature OR a verified webhook event.
3. **Grace Period & Expiry:** When `current_period_end` passes without renewal, subscription enters `past_due` for `SUBSCRIPTION_GRACE_DAYS` (default `5`), then transitions to `expired` and falls back to `free` entitlements cleanly.
4. **Safe Downgrades:** Downgrading a plan **never** deletes existing products, customers, invoices, or orders. Creation of new resources beyond the new limit is blocked with a clear `403/402 PLAN_LIMIT_REACHED` upgrade prompt.
5. **Audit Trail:** Every assignment, upgrade, downgrade, payment activation, cancellation, and expiry appends a row to `subscription_audit_logs`.
