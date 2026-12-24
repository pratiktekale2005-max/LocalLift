# LocalLift — Verified Review & Rating System

## 1. Eligibility & Anti-Spam
- Reviews require a **single-use signed/hashed review token** linked to a `completed` order (issued by the business via `POST /api/v1/reviews/request-token/{order_id}`).
- `UNIQUE(order_id)` ensures **no duplicate reviews** for the same completed transaction.
- Public review submissions are rate-limited (`enforce_public_rate_limit`) and validated server-side.
- New reviews start as `pending` (or published per moderation policy); **AI never auto-rejects genuine negative reviews**.

## 2. Moderation Workflow
Statuses: `pending` | `published` | `rejected` | `reported`
- Business owners can view all reviews for their tenant, post an official **owner response**, and **report** abusive reviews.
- Super Admins moderate `reported` / `pending` reviews via `/admin/reviews` with full audit logging.
- Public storefront displays **only `published` reviews**, aggregate star rating, review count, sorting (`newest`, `highest`, `lowest`), and star filter.
