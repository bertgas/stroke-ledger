// Offline support: the app shell is cached so the scorecard opens with no signal on the course.
// Same-origin files: serve from cache, refresh in the background. Cross-origin requests (course API, fonts) pass through.
const CACHE = 'stroke-ledger-v103';
const SHELL = ['./', './index.html', './firebase-config.js', './maps-config.js', './theme.js', './manifest.webmanifest', './icon-180.png', './icon-192.png', './icon-512.png', './privacy.html', './terms.html', './legal.css'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== location.origin) return;
  if (url.searchParams.has('sl-check')) return; // the app's "is there a newer version?" check goes straight to the network
  // The page itself: network first, so opening the app with signal always loads the latest version. With no or slow signal
  // (over 3 s) the cached copy opens instead, and the network copy still updates the cache for next time.
  if (req.mode === 'navigate' || /\/(index\.html)?$/.test(url.pathname)) {
    e.respondWith(caches.open(CACHE).then(async c => {
      // Reopened by the light/dark switch: straight from the cache, so it is instant with weak or no signal.
      if (url.searchParams.has('sl-theme')) { const hit = await c.match(req, { ignoreSearch: true }); if (hit) return hit; }
      // no-store: skip Safari's HTTP cache (GitHub Pages allows 10 min), so a new deploy shows on the next open.
      const net = fetch(req.url, { cache: 'no-store', credentials: 'same-origin' }).then(r => { if (r.ok) c.put(req, r.clone()); return r; }).catch(() => null);
      const slow = new Promise(res => setTimeout(() => res(null), 3000));
      return (await Promise.race([net, slow])) || (await c.match(req, { ignoreSearch: true })) || (await net) || c.match('./index.html');
    }));
    return;
  }
  e.respondWith(caches.open(CACHE).then(async c => {
    const hit = await c.match(req, { ignoreSearch: true });
    const net = fetch(req).then(r => { if (r.ok) c.put(req, r.clone()); return r; }).catch(() => null);
    return hit || (await net) || c.match('./index.html');
  }));
});
