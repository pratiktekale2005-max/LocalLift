# LocalLift — Business Invoice Workflow

## 1. Separation of Concerns
- **Customer Business Invoices** (`invoices`, `invoice_items`, `invoice_payments`) belong to each tenant business and record bills issued to *their* customers.
- **LocalLift Subscription Billing** (`billing_history`, `payment_transactions`) tracks payments from the business *to LocalLift*. They are strictly separated in schema, APIs, and UI.

## 2. Invoice Numbering & Calculations
- Sequential tenant-scoped numbering (e.g., `INV-1001`, `INV-1002`), unique per `(business_id, invoice_number)`.
- Backend computes strictly from line items:
  - `line_total = unit_price * quantity`
  - `subtotal = SUM(line_total)`
  - `taxable_base = MAX(0, subtotal - discount_amount)`
  - `tax_amount = taxable_base * (tax_rate_percent / 100)` (ONLY when `tax_enabled=True` & rate explicitly configured by owner!)
  - `total_amount = taxable_base + tax_amount`
  - `amount_due = MAX(0, total_amount - amount_paid)`
- Never auto-applies GST or invents GSTINs. Draft and non-verified tax invoices carry clear notices.

## 3. Payment Status Lifecycle
- `draft` → editable before issuing; clearly labelled on PDF.
- `unpaid` → issued with `amount_paid == 0`.
- `partially_paid` → `0 < amount_paid < total_amount`.
- `paid` → `amount_paid >= total_amount`.
- `overdue` → computed/marked when `due_date < today` and `amount_due > 0`.
- `cancelled` → immutable cancelled record retained for audit history.
