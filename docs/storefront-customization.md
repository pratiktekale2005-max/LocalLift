# LocalLift — Storefront Customization & Themes

## 1. Supported Mobile-First Themes
| Theme Key | Best Suited For | Default Accent |
| --- | --- | --- |
| `retail` | General local retail & kirana | `#2455D6` (Royal Blue) |
| `grocery` | Kirana & grocery stores | `#15803D` (Fresh Green) |
| `clothing` | Boutiques, sarees & fashion | `#7C3AED` (Plum Indigo) |
| `food` | Home food, bakery & tiffin | `#C2410C` (Warm Terracotta) |
| `masala` | Spices & masala makers | `#B45309` (Saffron Amber) |
| `services` | Salons, clinics & freelancers | `#0F766E` (Deep Teal) |

## 2. Draft vs Published Isolation
- Owners save work-in-progress changes to `storefront_settings.draft_config` (JSON/JSONB).
- Public `/api/v1/storefront/public/{slug}` **never** reads `draft_config` — it serves only published columns & settings (`is_published=True` and `business.is_public=True`).
- Clicking **Publish Storefront** copies validated draft fields into the published columns and clears the draft state.

## 3. Sharing & QR Codes
- Backend endpoint `GET /api/v1/storefront/qr` generates a crisp, downloadable **SVG QR code** pointing exclusively to the validated public storefront URL (`{FRONTEND_URL}/store/{slug}`), built with ReportLab's `QrCodeWidget`.
