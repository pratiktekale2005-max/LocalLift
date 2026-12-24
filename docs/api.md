# LocalLift — REST API Specification

**Base Prefix:** `/api/v1`  
**Documentation UI:** `/docs` (Swagger UI) & `/redoc` (dev/authorized)  
**Format:** JSON (`application/json`)  
**Auth Mechanism:** `HttpOnly` JWT access cookie (Bearer header supported for automated tests/clients)

---

## 1. Standard Response & Error Format

### Success (Single Item)
```json
{
  "data": { "id": "..." },
  "meta": {}
}
```

### Success (Paginated List)
```json
{
  "data": [],
  "meta": { "page": 1, "page_size": 20, "total": 0, "total_pages": 0 }
}
```

### Error
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable message",
    "details": []
  }
}
```

---

## 2. API Route Groups

| Group | Base Path | Key Endpoints | Access |
| --- | --- | --- | --- |
| **Health** | `/api/v1/health` | `GET /` (app + DB readiness status) | Public |
| **Auth** | `/api/v1/auth` | `POST /register`, `/login`, `/logout`, `/refresh`, `/verify-email`, `/forgot-password`, `/reset-password`, `GET /me` | Public / Auth |
| **Users** | `/api/v1/users` | `GET /profile`, `PATCH /profile`, `PATCH /language`, `POST /change-password` | Auth |
| **Businesses** | `/api/v1/businesses` | `POST /`, `GET /current`, `PATCH /current`, `GET /public/{slug}`, `GET /staff`, `POST /staff`, `PATCH /staff/{id}` | Auth / Public (`slug`) |
| **Categories** | `/api/v1/categories` | `GET /business`, `GET /products`, `POST /products`, `PATCH /products/{id}`, `DELETE /products/{id}` | Public (`business`) / Tenant (`products`) |
| **Products** | `/api/v1/products` | `GET /`, `POST /`, `GET /{id}`, `PATCH /{id}`, `DELETE /{id}`, `POST /{id}/images`, `DELETE /{id}/images/{img_id}`, `GET /media/{bid}/{pid}/{file}` | Tenant / Public media |
| **Customers** | `/api/v1/customers` | `GET /`, `POST /`, `GET /{id}`, `PATCH /{id}`, `POST /{id}/consents`, `POST /{id}/anonymise` | Tenant |
| **Enquiries** | `/api/v1/enquiries` | `POST /public/{slug}`, `GET /`, `PATCH /{id}`, `POST /{id}/convert-order` | Public / Tenant |
| **Orders** | `/api/v1/orders` | `GET /`, `POST /`, `GET /{id}`, `PATCH /{id}/status` | Tenant |
| **Storefront** | `/api/v1/storefront` | `GET /settings`, `PATCH /settings` (owner), `GET /public/{slug}`, `GET /public-sitemap`, `POST /public/{slug}/events` | Tenant / Public |
| **Dashboard** | `/api/v1/dashboard` | `GET /summary` | Tenant |
| **Inventory** | `/api/v1/inventory` | `GET /summary`, `GET /low-stock`, `GET /transactions`, `POST /adjust` | Tenant |
| **Invoices** | `/api/v1/invoices` | `GET /`, `POST /`, `GET /{id}`, `GET /{id}/pdf` | Tenant |
| **AI Assistant** | `/api/v1/ai` | `GET /status`, `POST /marketing`, `POST /product-description`, `POST /festival`, `POST /insights`, `POST /translate`, `GET /history` | Tenant (Rate-limited) |
| **Analytics** | `/api/v1/analytics` | `GET /dashboard`, `GET /storefront`, `POST /events/public/{slug}` | Tenant / Public |
| **Subscriptions** | `/api/v1/subscriptions` | `GET /plans`, `GET /current`, `GET /usage`, `POST /request-change` | Public / Owner |
| **Notifications** | `/api/v1/notifications` | `GET /`, `PATCH /{id}/read`, `POST /read-all` | Tenant |
| **Support** | `/api/v1/support` | `GET /tickets`, `POST /tickets`, `GET /tickets/{id}` | Tenant |
| **Super Admin** | `/api/v1/admin` | `GET /overview`, `GET /businesses`, `PATCH /businesses/{id}/status`, `GET /plans`, `PATCH /plans/{id}`, `GET /ai-usage`, `GET /tickets`, `PATCH /tickets/{id}` | `super_admin` only |

---

## 3. Common Query Parameters

List endpoints support:
- `page` (default `1`, min `1`)
- `page_size` (default `20`, max `100`)
- `search` (sanitized ILIKE filter)
- `sort_by` & `sort_dir` (`asc` | `desc`, allow-listed fields only)
- Domain filters (e.g., `status`, `category_id`, `date_from`, `date_to`, `availability`)

---

## 4. HTTP Status Conventions

- `200 OK` — Successful read/update
- `201 Created` — Resource created
- `204 No Content` — Successful delete
- `400 Bad Request` — Business rule violation (e.g., negative stock, slug invalid)
- `401 Unauthorized` — Missing/expired authentication
- `403 Forbidden` — Role or tenant permission denied
- `404 Not Found` — Resource not found (also returned for cross-tenant ID probes to avoid enumeration)
- `409 Conflict` — Duplicate email, slug, SKU, or plan limit reached
- `422 Unprocessable Entity` — Schema validation failure
- `429 Too Many Requests` — Rate limit or AI quota exceeded
- `503 Service Unavailable` — External AI/payment provider not configured
