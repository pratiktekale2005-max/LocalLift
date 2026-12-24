/* LocalLift Safe Service Worker
 * Strictly caches ONLY non-sensitive static shell assets.
 * NEVER caches /api/*, auth responses, session cookies, CRM, orders, invoices, or payment data.
 */
const CACHE_NAME = "locallift-shell-v1";
const STATIC_SHELL = ["/offline", "/icons/icon-192.svg", "/icons/icon-512.svg"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(STATIC_SHELL))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  // NEVER cache API calls, authenticated dashboard/admin routes, or auth pages
  const sensitivePrefixes = ["/api/", "/dashboard", "/admin", "/onboarding", "/login", "/register"];
  if (sensitivePrefixes.some((p) => url.pathname.startsWith(p))) {
    return;
  }

  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).catch(() => caches.match("/offline"))
    );
    return;
  }

  if (STATIC_SHELL.includes(url.pathname)) {
    event.respondWith(
      caches.match(request).then((cached) => cached || fetch(request))
    );
  }
});
