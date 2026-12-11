// Drawer navigasi HP — KasirStok.
//
// Membuka/menutup sidebar sebagai drawer di layar kecil.
// Logika navigasi tetap di tautan biasa — file ini hanya toggle class.
document.addEventListener('DOMContentLoaded', function () {
  var burger = document.getElementById('nav-burger');
  var backdrop = document.getElementById('nav-backdrop');
  if (!burger || !backdrop) return;

  function openNav() { document.body.classList.add('nav-open'); }
  function closeNav() { document.body.classList.remove('nav-open'); }

  burger.addEventListener('click', openNav);
  backdrop.addEventListener('click', closeNav);
  document.querySelectorAll('.sidebar nav a').forEach(function (a) {
    a.addEventListener('click', closeNav);
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeNav();
  });
});
