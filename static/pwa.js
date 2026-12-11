// Daftarkan service worker PWA KasirStok.
// sw.js disajikan dari root (route /sw.js) supaya cakupannya seluruh aplikasi.
if ('serviceWorker' in navigator) {
  window.addEventListener('load', function () {
    navigator.serviceWorker.register('/sw.js').catch(function () {
      // PWA opsional: aplikasi tetap jalan normal tanpa service worker.
    });
  });
}
