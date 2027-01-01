const CACHE = 'subhartha-v2';
const PRECACHE = [
  './',
  './index.html',
  './manifest.json',
  './subhartha-icon-192.png',
  './subhartha-icon-512.png',
  './apple-touch-icon.png',
  './subhartha-icon.svg'
];

self.addEventListener('install', e => {
  e.waitUntil(
    caches.open(CACHE)
      .then(c => Promise.allSettled(PRECACHE.map(url => c.add(url))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  const u = new URL(e.request.url);
  const isSameOrigin = u.origin === self.location.origin;
  const isHtmlOrFeed =
    e.request.mode === 'navigate' ||
    u.pathname.endsWith('.html') ||
    u.pathname.endsWith('/') ||
    u.pathname.includes('live-market.json') ||
    u.hostname.includes('api.mfapi.in') ||
    u.hostname.includes('open.er-api.com');

  if (isHtmlOrFeed) {
    e.respondWith(
      fetch(e.request)
        .then(res => {
          if (isSameOrigin && res && res.ok) {
            const copy = res.clone();
            caches.open(CACHE).then(c => c.put(e.request, copy)).catch(() => {});
          }
          return res;
        })
        .catch(() => caches.match(e.request).then(r => r || caches.match('./index.html')))
    );
    return;
  }

  if (isSameOrigin) {
    e.respondWith(
      caches.match(e.request).then(cached => cached || fetch(e.request).then(res => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then(c => c.put(e.request, copy)).catch(() => {});
        }
        return res;
      }))
    );
  }
});
