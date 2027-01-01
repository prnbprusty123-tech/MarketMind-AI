const CACHE = 'subhartha-v1';
self.addEventListener('install', e => {
  e.waitUntil(
    caches.open(CACHE)
      .then(c => c.addAll(['./', './index.html', './manifest.json']))
      .then(() => self.skipWaiting())
  );
});
self.addEventListener('fetch', e => {
  const u = e.request.url;
  if (u.includes('api.mfapi.in') || u.includes('open.er-api.com') || u.includes('live-market.json')) {
    e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));
    return;
  }
  e.respondWith(caches.match(e.request).then(r => r || fetch(e.request)));
});
