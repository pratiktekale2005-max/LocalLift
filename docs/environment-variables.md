# LocalLift — Environment Variables & Secrets Matrix

**Rule:** Store real secrets **only** in Vercel/Render secret management. Use distinct `JWT_SECRET_KEY` and `DATABASE_URL` values for local, staging, and production.

## Backend (`backend/.env` locally / Render Environment Variables in cloud)

| Variable | Local | Staging | Production | Required? | Notes |
| --- | --- | --- | --- | --- | --- |
| `APP_NAME` | `LocalLift API` | `LocalLift API (Staging)` | `LocalLift API` | Yes | Service display name |
| `APP_ENV` | `development` | `staging` | `production` | Yes | Disables `/docs` in `production`; enables strict startup validation in `staging`/`production` |
| `DEBUG` | `false` | `false` | `false` | Yes | Never `true` in cloud |
| `API_V1_PREFIX` | `/api/v1` | `/api/v1` | `/api/v1` | Yes | REST route prefix |
| `DATABASE_URL` | `postgresql+psycopg://...` | Managed Staging PG (`?sslmode=require`) | Managed Prod PG (`?sslmode=require`) | **Yes (cloud)** | Validated non-SQLite in `staging`/`production`; auto-normalizes `postgres://` |
| `JWT_SECRET_KEY` | Random 48B URL-safe | Distinct random 48B URL-safe | Distinct random 48B URL-safe | **Yes (cloud)** | Validated `>= 32` chars, rejects placeholders |
| `JWT_ALGORITHM` | `HS256` | `HS256` | `HS256` | Yes | Signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | `30` | `30` | Yes | Short-lived access JWT |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | `7` | `7` | Yes | Rotated HttpOnly refresh cookie |
| `FRONTEND_URL` | `http://localhost:3000` | `https://staging.locallift.in` | `https://locallift.in` | **Yes (cloud)** | Used in email/reset/storefront links |
| `CORS_ORIGINS` | `http://localhost:3000` | `https://staging.locallift.in` | `https://locallift.in` | **Yes (cloud)** | Rejects `localhost` in `production` |
| `COOKIE_SECURE` | `false` | `true` | `true` | **Yes (cloud)** | Enforced `true` in `staging`/`production` |
| `COOKIE_SAMESITE` | `lax` | `lax` (or `none` if cross-domain) | `lax` | Yes | Prefer shared root domain so `lax` works |
| `COOKIE_DOMAIN` | *(empty)* | `.locallift.in` (if custom domain) | `.locallift.in` | Optional | Leave empty when using `*.onrender.com` |
| `AUTH_RATE_LIMIT_ENABLED` | `true` | `true` | `true` | Yes | Auth endpoint throttling |
| `AUTH_RATE_LIMIT_PER_MINUTE` | `20` | `20` | `20` | Yes | Per-IP rate limit |
| `AI_PROVIDER` | `none` | `none` / `gemini` / `openai` | `none` / `gemini` / `openai` | Optional | Graceful fallback when `none` |
| `GEMINI_API_KEY` / `OPENAI_API_KEY` | *(empty)* | Staging key | Prod key | If AI enabled | Server-side only |
| `GEMINI_MODEL` / `OPENAI_MODEL` | `gemini-2.5-flash` / `gpt-4o-mini` | Same | Same | Optional | Default models |
| `AI_REQUEST_TIMEOUT_SECONDS` | `25` | `25` | `25` | Optional | Timeout guard |
| `AI_RATE_LIMIT_PER_MINUTE` | `10` | `10` | `10` | Optional | Per-user/business cap |
| `AI_MONTHLY_LIMIT` | `100` | `100` | `100` | Optional | Default cap |
| `STORAGE_PROVIDER` | `local` | `local` | `cloudinary` *(adapter pending)* | Optional | See `storage.py` — Cloudinary upload adapter must be completed before prod switch |
| `UPLOAD_DIR` | `uploads` | `uploads` | *(ephemeral on Render)* | Local only | Move to object storage for prod |
| `CLOUDINARY_CLOUD_NAME` / `API_KEY` / `API_SECRET` | *(empty)* | *(empty)* | Prod creds | Pending adapter | Empty strings normalized to `None` |
| `EMAIL_PROVIDER` | `console` | `console` | `smtp` *(adapter pending)* | Optional | `email.py` currently logs warnings if `smtp` selected |
| `SMTP_HOST` / `PORT` / `USER` / `PASSWORD` / `EMAIL_FROM` | *(empty)* / `587` | Staging SMTP | Prod SMTP | Pending adapter | Do not claim live delivery until verified |
| `PAYMENT_PROVIDER` | `none` | `none` or `razorpay` (**test only**) | `none` or `razorpay` | Optional | `rzp_live_` rejected in `staging`; `rzp_test_` rejected in `production` |
| `RAZORPAY_KEY_ID` / `KEY_SECRET` / `WEBHOOK_SECRET` | *(empty)* | `rzp_test_...` | `rzp_live_...` *(approval req.)* | If payments on | Never expose secrets to frontend |
| `SUBSCRIPTION_GRACE_DAYS` / `PERIOD_DAYS` | `5` / `30` | `5` / `30` | `5` / `30` | Optional | Billing lifecycle |

## Frontend (`frontend/.env.local` locally / Vercel Environment Variables)

| Variable | Local | Staging | Production | Required? |
| --- | --- | --- | --- | --- |
| `NEXT_PUBLIC_APP_NAME` | `LocalLift` | `LocalLift (Staging)` | `LocalLift` | Yes |
| `NEXT_PUBLIC_SITE_URL` | `http://localhost:3000` | `https://staging.locallift.in` | `https://locallift.in` | Yes |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000/api/v1` | `https://api-staging.locallift.in/api/v1` | `https://api.locallift.in/api/v1` | Yes |

> Never put any secret, private key, DB URL, or `RAZORPAY_KEY_SECRET` into a `NEXT_PUBLIC_*` variable.
