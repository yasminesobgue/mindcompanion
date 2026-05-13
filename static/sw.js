// MindCompanion++ Service Worker
const CACHE = "mindcompanion-v1";
const STATIC = [
  "/static/css/style.css",
  "/static/css/auth.css",
  "/static/css/dashboard.css",
  "/static/js/chat.js",
  "/static/js/app.js",
  "/static/js/auth.js",
  "/static/js/dashboard.js",
  "/static/js/onboarding.js",
  "/static/manifest.json",
];

// Install — cache static assets
self.addEventListener("install", e => {
  e.waitUntil(
    caches.open(CACHE).then(c => c.addAll(STATIC)).then(() => self.skipWaiting())
  );
});

// Activate — clean old caches
self.addEventListener("activate", e => {
  e.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

// Fetch — network first, fall back to cache for static assets
self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);

  // Always go network-first for API calls and HTML pages
  if (url.pathname.startsWith("/chat") ||
      url.pathname.startsWith("/api") ||
      url.pathname === "/" ||
      url.pathname === "/login-page" ||
      url.pathname === "/dashboard") {
    e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));
    return;
  }

  // Cache-first for static assets
  e.respondWith(
    caches.match(e.request).then(cached => cached || fetch(e.request).then(res => {
      if (res.ok && url.pathname.startsWith("/static/")) {
        const clone = res.clone();
        caches.open(CACHE).then(c => c.put(e.request, clone));
      }
      return res;
    }))
  );
});
