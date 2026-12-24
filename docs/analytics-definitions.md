# LocalLift — Analytics Calculation Definitions

All calculations execute in SQL against authoritative tenant-scoped database records (`business_id` verified from session).

| Metric | Calculation Definition | Notes |
| --- | --- | --- |
| **Gross Sales** | `SUM(orders.subtotal)` where `status != 'cancelled'` and `created_at` within range | Excludes cancelled orders |
| **Discounts** | `SUM(orders.discount_amount)` where `status != 'cancelled'` | Tracks applied manual discounts |
| **Refunds** | `0.00` (online payment refunds not yet active in Phase 4) | Explicitly displayed as `0.00` / not applicable |
| **Net Sales** | `SUM(orders.total_amount)` where `status != 'cancelled'` | Manual/enquiry-recorded order totals (not verified gateway revenue) |
| **Total Orders** | `COUNT(orders.id)` within date range | Includes all statuses |
| **Completed / Pending / Cancelled Orders** | Filtered `COUNT(orders.id)` by `status` | Pending = `pending`, `confirmed`, `processing`, `ready` |
| **Average Order Value (AOV)** | `Net Sales / Non-Cancelled Order Count` | `0.00` when zero non-cancelled orders |
| **Enquiry Conversion Rate** | `(Converted Enquiries / Total Enquiries) × 100` | Rounded to 1 decimal place; `0.0%` when zero enquiries |
| **Top / Low-Performing Products** | Aggregated `order_items.quantity` and `order_items.line_total` for non-cancelled orders | Low-performing lists active products with `0` or fewest orders |
| **Returning Customer %** | `(Customers with ≥2 non-cancelled orders / Customers with ≥1 order) × 100` | Aggregated count only — no PII exposed |
| **Date Filters** | `today`, `last_7d`, `last_30d`, `this_month`, `previous_month`, `custom` | Evaluated in UTC consistently (clearly documented in response `meta`) |
| **CSV Export** | Formula-injection safe (`=`, `+`, `-`, `@` prefixed with `'`) | Tenant-isolated, owner/staff authorized |
