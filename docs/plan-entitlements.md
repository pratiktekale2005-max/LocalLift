# LocalLift — Plan Entitlements Matrix (Configurable Experiments)

Limits and feature flags live in the database (`subscription_plans` + `plan_entitlements`) and are editable by `super_admin` — never hardcoded across routes.

| Entitlement Key | Free (₹0) | Starter (₹199) | Growth (₹499) | Pro (₹999) |
| --- | :---: | :---: | :---: | :---: |
| `max_products` (`-1` = unlimited) | `10` | `50` | `250` | `-1` |
| `monthly_ai_requests` | `10` | `30` | `150` | `500` |
| `max_staff` | `1` | `1` | `3` | `10` |
| `inventory_enabled` | `false` | `true` | `true` | `true` |
| `advanced_analytics_enabled` | `false` | `false` | `true` | `true` |
| `ai_marketing_enabled` | `true` | `true` | `true` | `true` |
| `custom_storefront_enabled` | `false` | `false` | `true` | `true` |
| `priority_support` | `false` | `false` | `false` | `true` |

> **Note:** Prices and limits are initial pilot experiments, not validated market pricing. Enforcement runs strictly on the backend via `backend/app/services/entitlements.py`.
