# LocalLift — Customer Support Ticket Workflow

## 1. Statuses & Priority
- **Statuses:** `open` → `in_progress` → `waiting_customer` → `resolved` → `closed`
- **Priorities:** `low` | `normal` | `high` | `urgent`
- **Categories:** `storefront` | `products` | `orders` | `billing` | `technical` | `other`

## 2. Privacy & Internal Notes
- Business owners/staff see **only** their own tenant's tickets and public replies (`is_internal_note=False`).
- Super Admins can add **internal notes** (`is_internal_note=True`), which are strictly stripped from tenant-facing API responses!
- Every ticket status change or admin response is recorded in `audit_logs`.
- Optional attachments use the existing magic-byte validation abstraction (PNG/JPEG/WebP, max 3 MB, random UUID filenames).
