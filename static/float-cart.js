// Bar keranjang mengambang (khusus HP) — redesign modern KasirStok.
//
// Tugas file ini HANYA menampilkan/menyembunyikan bar + membuka/menutup
// keranjang sebagai bottom sheet. Logika checkout, keranjang, dan total
// tetap sepenuhnya di app.js — file ini hanya MEMBACA DOM yang sudah
// di-render app.js (#cart-body, #total) lewat MutationObserver.
document.addEventListener('DOMContentLoaded', function () {
  var posApp = document.getElementById('pos-app');
  if (!posApp) return;
  var bar = document.getElementById('float-bar');
  var panel = posApp.querySelector('.cart-panel');
  var backdrop = document.getElementById('cart-backdrop');
  var closeBtn = document.getElementById('cart-close');
  var openBtn = document.getElementById('float-bar-btn');
  var countEl = document.getElementById('float-bar-count');
  var totalEl = document.getElementById('float-bar-total');
  var cartBody = document.getElementById('cart-body');
  var totalSrc = document.getElementById('total');
  if (!bar || !panel || !backdrop || !closeBtn || !openBtn || !countEl || !totalEl || !cartBody || !totalSrc) return;

  function openSheet() {
    posApp.classList.add('cart-open');
    document.body.classList.add('sheet-open');
  }

  function closeSheet() {
    posApp.classList.remove('cart-open');
    document.body.classList.remove('sheet-open');
  }

  // Hitung isi keranjang dari baris yang dirender app.js:
  // tiap baris item punya tombol data-action="plus"; baris "Keranjang
  // kosong" tidak punya, jadi otomatis tidak terhitung.
  function sync() {
    var count = 0;
    cartBody.querySelectorAll('tr').forEach(function (tr) {
      var plus = tr.querySelector('button[data-action="plus"]');
      if (!plus) return;
      var cell = plus.closest('td');
      var span = cell ? cell.querySelector('span') : null;
      count += parseInt(span ? span.textContent : '1', 10) || 0;
    });
    var hasItems = count > 0;
    bar.classList.toggle('show', hasItems);
    document.body.classList.toggle('float-on', hasItems);
    if (hasItems) {
      countEl.textContent = count + ' item';
      var newTotal = (totalSrc.textContent || '').trim();
      if (totalEl.textContent !== newTotal) {
        totalEl.textContent = newTotal;
        if (!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches)) {
          totalEl.classList.remove('pulse');
          void totalEl.offsetWidth;
          totalEl.classList.add('pulse');
        }
      }
    } else {
      closeSheet();
    }
  }

  // app.js me-render ulang #cart-body + #total di setiap perubahan
  // keranjang/diskon — amati panel keranjang, sinkronkan bar.
  var observer = new MutationObserver(sync);
  observer.observe(panel, { childList: true, subtree: true, characterData: true });

  openBtn.addEventListener('click', openSheet);
  closeBtn.addEventListener('click', closeSheet);
  backdrop.addEventListener('click', closeSheet);
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeSheet();
  });

  sync();
});
