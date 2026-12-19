/* OasisGuard AI v0.8.1 — Hardened Offline-Shell Service Worker (PWA)
 * Caches static UI shell and icons ONLY.
 * NEVER caches /api/* endpoints, non-GET requests, authenticated responses, Set-Cookie,
 * or responses carrying Cache-Control: no-store / private.
 */
const CACHE_NAME = "oasisguard-shell-v099";
const SHELL_ASSETS = [
  "/app",
  "/app?source=pwa",
  "/",
  "/manifest.json",
  "/icon.svg",
  "/static/styles.css?v=0.8.3-r1",
  "/static/app.js?v=0.8.3-r1",
  "/static/icons/icon-192.png",
  "/static/icons/icon-512.png",
  "/static/icons/apple-touch-icon-180.png",
  "/static/landing/style.css?v=0.8.2-l1",
  "/static/landing/app.js?v=0.8.2-l1",
  "/static/landing/water.js?v=0.8.2-l1",
];

function isDashboardNavigation(url) {
  return (
    url.pathname === "/app" ||
    url.pathname === "/app/" ||
    (url.pathname === "/" && (url.searchParams.get("source") === "pwa" || url.searchParams.has("page")))
  );
}

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(SHELL_ASSETS)).catch(() => {})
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
  if (event.request.method !== "GET") {
    return;
  }
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin || url.pathname.startsWith("/api/")) {
    return;
  }
  event.respondWith(
    fetch(event.request)
      .then((resp) => {
        const cc = (resp.headers.get("Cache-Control") || "").toLowerCase();
        const hasSetCookie = resp.headers.has("Set-Cookie");
        const cacheable =
          resp &&
          resp.status === 200 &&
          resp.type === "basic" &&
          !hasSetCookie &&
          !cc.includes("no-store") &&
          !cc.includes("private");
        if (cacheable) {
          const clone = resp.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone)).catch(() => {});
        }
        return resp;
      })
      .catch(async () => {
        const cached = await caches.match(event.request);
        if (cached) {
          return cached;
        }
        if (event.request.mode === "navigate") {
          if (isDashboardNavigation(url)) {
            // Never return the landing page shell for a dashboard navigation request.
            return (await caches.match("/app")) || (await caches.match("/app?source=pwa"));
          }
          if (url.pathname === "/") {
            return caches.match("/");
          }
        }
        return Response.error();
      })
  );
});
