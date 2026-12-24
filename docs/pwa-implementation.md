# LocalLift — PWA Implementation & Safety Guide

## 1. Assets & Configuration
- **Manifest:** `frontend/app/manifest.ts` (Next.js App Router dynamic `/manifest.webmanifest`)
- **Icons:** `frontend/public/icons/icon-192.svg` and `icon-512.svg` (scalable brand icons)
- **Service Worker:** `frontend/public/sw.js` with update notification banner & install prompt component (`components/pwa/pwa-manager.tsx`).
- **Offline Fallback:** `frontend/app/offline/page.tsx`

## 2. Strict Safe-Caching Policy
The service worker caches **only** non-sensitive static shell assets (`/offline`, icons, manifest).  
It **explicitly bypasses** all requests to:
- `/api/*` (never caches API responses, auth/session payloads, CRM, orders, invoices, or payment data!)
- `/dashboard/*`, `/admin/*`, `/onboarding/*`, `/login`, `/register`

## 3. iOS Installation Steps & Limitations
- **Android / Desktop Chrome/Edge:** Supports native `beforeinstallprompt` install button automatically.
- **iOS Safari:** Does not fire `beforeinstallprompt`. Users install manually via **Share icon → Add to Home Screen**. Background sync and push notifications require Safari Web Push opt-in on supported iOS versions.
