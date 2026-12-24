# LocalLift — Inventory Lifecycle & Workflow

## 1. Core Tables
- `products.stock_quantity` — Authoritative current stock count (non-negative check constraint unless `allow_negative_stock=True` on `inventory_settings`).
- `inventory_settings` — Per-business `allow_negative_stock` toggle and per-product optional overrides (`opening_stock`, `reorder_quantity`, `supplier_name`, `supplier_phone`).
- `inventory_movements` — Immutable append-only audit trail recording `previous_quantity`, `quantity_change`, `new_quantity`, `movement_type` (`initial_stock`, `purchase`, `sale`, `return`, `damage`, `manual_adjustment`), `reason`, `related_order_id`, `actor_user_id`, and `created_at`.

## 2. Order Lifecycle Stock Integration
To guarantee **zero double deductions** and safe **cancellation restoration**:
- Each `Order` tracks `stock_deducted: bool` and `stock_restored: bool`.
- When an order transitions into `confirmed`, `processing`, `ready`, or `completed`:
  - If `stock_deducted` is `False`, atomically deduct each item's `quantity` from `Product.stock_quantity` (checking non-negative constraint unless `allow_negative_stock=True`), write a `sale` movement row, set `stock_deducted = True`, and emit low-stock / out-of-stock notifications when thresholds are crossed.
  - Subsequent status changes (e.g., `confirmed` → `processing` → `ready` → `completed`) see `stock_deducted == True` and **never** deduct again.
- When an order transitions to `cancelled`:
  - If `stock_deducted` is `True` and `stock_restored` is `False`, atomically add each item's `quantity` back to `Product.stock_quantity`, write a `return` movement row, and set `stock_restored = True`.
  - Cancelling a `pending` order where stock was never deducted creates zero erroneous movements.
- On PostgreSQL, `SELECT ... FOR UPDATE` locks affected product rows within the transaction to prevent race conditions during concurrent updates.

## 3. Low-Stock & Out-of-Stock Alerts
- When a stock change leaves `stock_quantity == 0`, product status may show out-of-stock and an `out_of_stock` notification is created.
- When `0 < stock_quantity <= low_stock_threshold`, a `low_stock` notification is created.
- Duplicate unread alerts for the same product & alert type are suppressed to keep notifications calm and actionable.
