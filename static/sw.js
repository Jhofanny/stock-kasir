// Service worker KasirStok (PWA).
//
// Aturan keras:
// - Aset statis (/static/*) BOLEH di-cache: buka cepat + shell tetap tampil offline.
// - Halaman & API SELALU dari jaringan: transaksi (checkout dsb.) tidak
//   pernah di-cache dan tidak pernah dilayani dari cache.
// - Hanya request GET yang disentuh; POST dibiarkan lewat ke jaringan.
const CACHE = 'kasirstok-v2'; // naikkan tiap ada perubahan shell agar cache lama dibersihkan saat activate
const SHELL = [
  '/login',
  '/static/style.css',
  '/static/app.js',
  '/static/nav-drawer.js',
  '/static/float-cart.js',
  '/static/pwa.js',
  '/static/favicon.svg',
  '/static/icon-192.png',
  '/static/icon-512.png',
  '/static/fonts/jakarta-latin.woff2',
  '/static/manifest.webmanifest',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return; // POST (checkout dsb.) selalu jaringan.
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  if (url.pathname.startsWith('/static/')) {
    // Aset statis: pakai cache dulu, perbarui di belakang layar.
    event.respondWith(
      caches.match(req).then((hit) => {
        const net = fetch(req).then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(CACHE).then((c) => c.put(req, copy));
          }
          return res;
        }).catch(() => hit);
        return hit || net;
      })
    );
    return;
  }

  // Halaman & API: jaringan dulu; kalau offline, pakai cache bila ada.
  event.respondWith(
    fetch(req).then((res) => {
      if (res.ok && (url.pathname === '/' || url.pathname === '/login')) {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(req, copy));
      }
      return res;
    }).catch(() => caches.match(req))
  );
});
