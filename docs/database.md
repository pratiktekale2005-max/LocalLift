# LocalLift — Database Design & ER Diagram

**Database:** PostgreSQL (17/18/19 compatible)  
**ORM:** SQLAlchemy 2.x with Alembic migrations  
**Primary Keys:** UUID v4 (prevents enumerable IDs across tenants)  
**Timestamps:** `created_at` and `updated_at` in UTC (`TIMESTAMPTZ`)

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ BUSINESS_MEMBERS : "belongs to"
    USERS ||--o{ AUDIT_LOGS : "performs"
    USERS ||--o{ SUPPORT_TICKETS : "opens"
    USERS ||--o{ NOTIFICATIONS : "receives"

    BUSINESS_CATEGORIES ||--o{ BUSINESSES : "classifies"
    BUSINESSES ||--o{ BUSINESS_MEMBERS : "has staff/owner"
    BUSINESSES ||--o{ PRODUCT_CATEGORIES : "defines"
    BUSINESSES ||--o{ PRODUCTS : "owns"
    BUSINESSES ||--o{ CUSTOMERS : "manages"
    BUSINESSES ||--o{ ENQUIRIES : "receives"
    BUSINESSES ||--o{ ORDERS : "tracks"
    BUSINESSES ||--o{ INVENTORY_TRANSACTIONS : "logs"
    BUSINESSES ||--o{ INVOICES : "issues"
    BUSINESSES ||--o{ SUBSCRIPTIONS : "subscribes"
    BUSINESSES ||--o{ AI_USAGE_LOGS : "consumes"
    BUSINESSES ||--o{ STOREFRONT_ANALYTICS : "records"
    BUSINESSES ||--o{ SUPPORT_TICKETS : "files"
    BUSINESSES ||--o{ NOTIFICATIONS : "scopes"
    BUSINESSES ||--o{ AUDIT_LOGS : "scopes"

    SUBSCRIPTION_PLANS ||--o{ SUBSCRIPTIONS : "defines"
    PRODUCT_CATEGORIES ||--o{ PRODUCTS : "groups"

    CUSTOMERS ||--o{ ENQUIRIES : "submits"
    CUSTOMERS ||--o{ ORDERS : "places"
    CUSTOMERS ||--o{ INVOICES : "billed to"

    PRODUCTS ||--o{ ENQUIRIES : "referenced by"
    PRODUCTS ||--o{ ORDER_ITEMS : "included in"
    PRODUCTS ||--o{ INVENTORY_TRANSACTIONS : "adjusted in"

    ORDERS ||--|{ ORDER_ITEMS : "contains"
    ORDERS ||--o| INVOICES : "generates"

    USERS {
        uuid id PK
        string email UK
        string phone
        string full_name
        string password_hash
        string platform_role
        string preferred_language
        boolean email_verified
        boolean is_active
        timestamptz last_login_at
        timestamptz created_at
    }

    BUSINESS_CATEGORIES {
        uuid id PK
        string slug UK
        string name_en
        string name_mr
        string name_hi
        boolean is_active
    }

    BUSINESSES {
        uuid id PK
        uuid category_id FK
        string name
        string slug UK
        text description
        string logo_url
        string cover_image_url
        string phone
        string whatsapp_number
        string email
        text address
        string city
        string state
        string pincode
        jsonb operating_hours
        jsonb social_links
        jsonb gallery_urls
        string gstin
        boolean is_public
        boolean is_indexed
        string status
        timestamptz created_at
    }

    BUSINESS_MEMBERS {
        uuid id PK
        uuid business_id FK
        uuid user_id FK
        string role
        jsonb permissions
        boolean is_active
        timestamptz created_at
    }

    PRODUCT_CATEGORIES {
        uuid id PK
        uuid business_id FK
        string name
        string slug
        int sort_order
        timestamptz created_at
    }

    PRODUCTS {
        uuid id PK
        uuid business_id FK
        uuid category_id FK
        string name
        string sku
        text description
        numeric price
        numeric discount_price
        int stock_quantity
        int low_stock_threshold
        string availability
        boolean is_featured
        string image_url
        jsonb gallery_urls
        timestamptz created_at
    }

    CUSTOMERS {
        uuid id PK
        uuid business_id FK
        string name
        string phone
        string email
        string city
        string source
        string category_tag
        text notes
        date enquiry_date
        date follow_up_date
        boolean consent_marketing
        timestamptz consent_timestamp
        timestamptz created_at
    }

    ENQUIRIES {
        uuid id PK
        uuid business_id FK
        uuid customer_id FK
        uuid product_id FK
        string visitor_name
        string visitor_phone
        text message
        string channel
        string status
        timestamptz created_at
    }

    ORDERS {
        uuid id PK
        uuid business_id FK
        uuid customer_id FK
        string order_number
        string status
        string payment_mode
        string payment_status
        numeric subtotal
        numeric discount_amount
        numeric tax_amount
        numeric total_amount
        text notes
        timestamptz created_at
    }

    ORDER_ITEMS {
        uuid id PK
        uuid order_id FK
        uuid product_id FK
        string product_name_snapshot
        int quantity
        numeric unit_price
        numeric line_total
    }

    INVENTORY_TRANSACTIONS {
        uuid id PK
        uuid business_id FK
        uuid product_id FK
        uuid actor_user_id FK
        string change_type
        int quantity_delta
        int quantity_after
        text reason
        uuid related_order_id FK
        timestamptz created_at
    }

    INVOICES {
        uuid id PK
        uuid business_id FK
        uuid order_id FK
        uuid customer_id FK
        string invoice_number
        jsonb business_snapshot
        jsonb customer_snapshot
        jsonb line_items
        numeric subtotal
        numeric discount_amount
        numeric tax_rate
        numeric tax_amount
        numeric total_amount
        string status
        timestamptz issued_at
    }

    SUBSCRIPTION_PLANS {
        uuid id PK
        string code UK
        string name
        numeric price_monthly_inr
        int max_products
        int max_staff
        int monthly_ai_requests
        jsonb feature_flags
        boolean is_active
    }

    SUBSCRIPTIONS {
        uuid id PK
        uuid business_id FK
        uuid plan_id FK
        string status
        timestamptz period_start
        timestamptz period_end
        string gateway_ref
        timestamptz created_at
    }

    AI_USAGE_LOGS {
        uuid id PK
        uuid business_id FK
        uuid user_id FK
        string feature
        string provider
        string model
        string language
        int estimated_tokens
        int latency_ms
        string status
        timestamptz created_at
    }

    NOTIFICATIONS {
        uuid id PK
        uuid business_id FK
        uuid user_id FK
        string title
        text body
        string type
        boolean is_read
        timestamptz created_at
    }

    SUPPORT_TICKETS {
        uuid id PK
        uuid business_id FK
        uuid user_id FK
        string category
        string subject
        text message
        string status
        text admin_response
        timestamptz resolved_at
        timestamptz created_at
    }

    STOREFRONT_ANALYTICS {
        uuid id PK
        uuid business_id FK
        uuid product_id FK
        string event_type
        string referrer_source
        string visitor_hash
        date event_date
        timestamptz created_at
    }

    AUDIT_LOGS {
        uuid id PK
        uuid business_id FK
        uuid actor_user_id FK
        string action
        string entity_type
        uuid entity_id
        jsonb metadata
        string ip_address
        timestamptz created_at
    }
```

---

## 2. Core Constraints & Indexes

| Table | Constraints & Key Indexes |
| --- | --- |
| `users` | `UNIQUE(email)`, `CHECK (preferred_language IN ('en','mr','hi'))`, `CHECK (platform_role IN ('user','super_admin'))` |
| `businesses` | `UNIQUE(slug)` (lowercase kebab-case), `INDEX(category_id)`, `INDEX(city, status)` |
| `business_members` | `UNIQUE(business_id, user_id)`, `INDEX(user_id, is_active)` |
| `product_categories` | `UNIQUE(business_id, slug)` |
| `products` | `INDEX(business_id, availability)`, `INDEX(business_id, category_id)`, `UNIQUE(business_id, sku)` (partial where `sku IS NOT NULL`), `CHECK (price >= 0)`, `CHECK (stock_quantity >= 0)`, `CHECK (low_stock_threshold >= 0)` |
| `customers` | `INDEX(business_id, phone)`, `INDEX(business_id, follow_up_date)` |
| `enquiries` | `INDEX(business_id, status, created_at DESC)` |
| `orders` | `UNIQUE(business_id, order_number)`, `INDEX(business_id, status, created_at DESC)` |
| `inventory_transactions` | Immutable append-only ledger; `INDEX(business_id, product_id, created_at DESC)` |
| `invoices` | `UNIQUE(business_id, invoice_number)`, `INDEX(business_id, issued_at DESC)` |
| `ai_usage_logs` | `INDEX(business_id, created_at DESC)` for monthly quota counting |
| `storefront_analytics` | `INDEX(business_id, event_date, event_type)` — `visitor_hash` uses daily salted hash (no raw IP stored) |
| `audit_logs` | Append-only; `INDEX(business_id, created_at DESC)`, `INDEX(actor_user_id, created_at DESC)` |

---

## 3. Privacy & Data Minimization Notes (DPDP Act Alignment)

- Raw customer IPs are **not** stored in `storefront_analytics`; daily-rotated hashed identifiers estimate unique visitors.
- Customer records carry explicit `consent_marketing` and `consent_timestamp` fields.
- Invoices store point-in-time JSON snapshots (`business_snapshot`, `customer_snapshot`) so historical invoices remain intact if business/customer details change later.
- AI prompts never include customer personal details unless explicitly requested and consented.
- Refresh token sessions (added in Phase 2 migration as `user_sessions`) store only **SHA-256 hashes** of refresh tokens for safe revocation and rotation.

---

## 4. Phase 3 Migration Applied (SQLite Test-Verified; PostgreSQL Pending)

Migration `20261224_0002_phase3_core.py` adds:
- `product_categories`, `products` (partial unique index on `(business_id, sku)` where `sku IS NOT NULL`), `product_images`
- `customers`, `customer_consents` (DPDP purpose & grant/withdrawal timestamps), `enquiries` (includes SHA-256 `submission_fingerprint`)
- `orders`, `order_items` (immutable `product_name_snapshot` & `unit_price_snapshot`)
- `storefront_settings` (includes future `custom_domain` & `domain_verified` fields), `storefront_analytics_events` (daily salted `visitor_hash`, no raw IP)
