# 🧾 KasirStok — Kasir + Stok Toko dalam Satu Aplikasi

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?style=flat-square&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/tests-33%2F33%20passing-brightgreen?style=flat-square)
![PWA](https://img.shields.io/badge/PWA-installable-5A0FC8?style=flat-square)
![Responsive](https://img.shields.io/badge/responsive-390px%20%7C%201440px-006B5F?style=flat-square)

**KasirStok** adalah aplikasi web untuk toko kecil yang menggabungkan **kasir (POS)**
dan **manajemen stok** dalam satu tempat — plus bisa di-install di HP seperti
aplikasi (PWA). Jualan mengurangi stok secara otomatis, setiap pergerakan stok
tercatat, dan laporan selalu bisa dilacak sampai ke transaksi asalnya. Dibangun
dengan Flask + SQLite — ringan, tanpa Docker, tanpa build step.

## 🔴 Live Demo

**https://tesproduk.my.id**

Akun demo tersedia di kotak demo pada halaman login (admin: semua fitur,
kasir: POS + lihat saja). Data demo di-reset setiap hari pukul 03:00 WIB.

## 📱 Tampilan

**Kasir di PC — bayar sampai struk selesai:**

![Kasir di PC](shots-live-https/redesign-live-checkout-d1440.png)

**Kasir di HP — bar keranjang mengambang, ketuk untuk buka keranjang:**

![Kasir di HP](shots-live-https/redesign-live-float-m390.png)

---

## ✨ Fitur

| Area | Isi |
|---|---|
| 🔐 Login | Role **admin** & **kasir**, session aman, password ter-hash |
| 📊 Dashboard | Penjualan hari ini, produk stok menipis, 5 produk terlaris, 5 transaksi terakhir |
| 🛒 Kasir (POS) | Cari produk, keranjang, diskon, bayar tunai + kembalian otomatis, struk siap cetak |
| 📦 Produk | CRUD, SKU, kategori, harga beli/jual, stok minimum, pencarian |
| 🔄 Stok | Barang masuk, barang keluar, penyesuaian (opname), riwayat lengkap per produk |
| 📈 Laporan | Ringkasan harian + laba kotor, penjualan 30 hari, daftar stok menipis |
| 📱 PWA | Install dari browser ke layar utama HP, ikon sendiri, tampil layar penuh, halaman login tetap terbuka saat offline |
| 🍔 Navigasi HP | Menu drawer (hamburger) — semua menu terjangkau tanpa geser |
| 🛍️ Bar keranjang | Bar mengambang di HP: jumlah item + total selalu terlihat, ketuk untuk buka keranjang sebagai bottom sheet |

## 🧠 Keputusan desain terpenting: stok itu buku besar

Stok **bukan** angka yang ditimpa. Setiap perubahan stok adalah satu baris di
tabel `stock_movements` (`in` / `out` / `sale` / `adjust`), dan stok produk =
`SUM(qty)` dari buku besar itu. Kolom `stock_cache` di produk hanya cache
tampilan yang di-update dalam transaksi DB yang sama.

Kenapa? Kalau ada salah input, cukup tambah koreksi — riwayat tidak hilang.
Selisih opname bisa ditelusuri sampai ke transaksi penyebabnya. Checkout
berjalan dalam **satu transaksi atomik** (`BEGIN IMMEDIATE`): stok kurang atau
bayar kurang → seluruh transaksi dibatalkan, stok tidak berkurang sepeser pun.

## 🚀 Cara jalan

```bash
cd kasir-stok
python -m venv venv && ./venv/bin/pip install -r requirements.txt
./venv/bin/python run.py --seed   # isi data demo (2 user, 12 produk, 3 transaksi)
# buka http://127.0.0.1:5000
```

Jalankan tes:

```bash
./venv/bin/python -m pytest tests/ -q
```

## 🧪 Tes — 33/33 hijau

| File | Yang diuji |
|---|---|
| `test_auth.py` | Login benar/salah, halaman tanpa login, kasir ditolak dari laporan |
| `test_products.py` | Tambah/ubah/hapus produk, validasi harga, SKU duplikat, pencarian |
| `test_stock.py` | Masuk/keluar/sesuai, stok minus ditolak, kasir tidak boleh ubah stok |
| `test_pos.py` | Checkout tunai + kembalian, diskon, bayar kurang gagal, **stok kurang gagal atomik**, struk, **checkout dengan `product_id` string dari browser**, **produk ganda melebihi stok ditolak** |
| `test_reports.py` | Total & laba harian benar, stok menipis, kasir ditolak |
| `test_pwa.py` | Manifest valid, ikon ada, route `/sw.js`, tag PWA di login & dashboard |

Verifikasi visual (Playwright, Chromium): halaman dicek di **1440px & 390px —
overflow 0px di semua halaman, tanpa error console**. Alur kasir dicek
ujung-ke-ujung sampai bayar + struk, di lokal dan di situs live.

## 🗂️ Struktur

```
kasir-stok/
├── app.py             # factory, auth, dashboard, route /sw.js
├── models.py          # skema SQLite + buku besar stok
├── routes_products.py # produk + stok masuk/keluar/sesuai
├── routes_pos.py      # kasir, checkout atomik, struk, transaksi
├── routes_reports.py  # laporan harian + stok menipis
├── seed.py            # data demo (2 user, 12 produk, 3 transaksi)
├── static/            # style.css, app.js, float-cart.js, nav-drawer.js,
│                      # pwa.js, sw.js, manifest.webmanifest, ikon PWA
├── templates/         # 10 halaman Jinja2
├── tests/             # 33 tes pytest
├── shots-live-https/  # screenshot verifikasi situs live
├── SPEC.md            # spesifikasi lengkap (kontrak pembangunan)
├── RENCANA-FITUR.md   # roadmap fitur (Fase 1–4, belum dibangun)
└── DEEPSEEK-USAGE.md  # log pemakaian token DeepSeek
```

## 🤖 Dibangun FULL DeepSeek — dengan verifikasi manusia

Seluruh kode aplikasi (Python, template, CSS, JS, dan tes) **ditulis oleh
DeepSeek** (`thirty/deepseek-v4.1-flash`) lewat koneksi ThirtyStore, dari
spesifikasi di `SPEC.md` — total **39.256 token** (36.482 pembangunan +
2.774 redesign).

Kode hasil DeepSeek **tidak** dipercaya mentah-mentah. Saat integrasi ditemukan
dan diperbaiki oleh integrator (ditemukan lewat **tes + screenshot**, bukan
dari laporan):

- `sale_items` memakai kolom `subtotal` (tidak ada) → `line_total`; `sales`
  dan `products` tanpa `created_at` (NOT NULL) → ditambahkan.
- Dashboard menghitung `string - timedelta` → diperbaiki ke `datetime` WIB.
- `stock_movements` di-join ke kolom `user_id` (tidak ada) → `created_by`.
- Seed: `create_user` tidak mengembalikan id, stok awal terhitung ganda,
  `UPDATE ... ORDER BY ... LIMIT` tidak valid di SQLite → semua diperbaiki.
- Nama endpoint di template tidak cocok dengan blueprint (`products.ubah`
  pakai `id` padahal route pakai `pid`, `receipt` padahal `pos.struk`) → diperbaiki.
- CSS `.main` tidak pernah dipakai template (`class="content"`) → seluruh
  desktop tertutup sidebar; ~30 class template belum ada di CSS → dilengkapi.
- Tes DeepSeek memakai nama field/kolom yang salah (`nama`, `price`) dan
  `login` sebagai fixture → diperbaiki ke kontrak asli.
- `receipt.html` memuat `css/app.css` (tidak ada) → `style.css` + favicon.
- **Bug checkout live**: browser mengirim `product_id` sebagai string,
  server menolaknya ("Produk tidak valid") → frontend `parseInt` + server
  terima string angka + gabung qty produk ganda sebelum cek stok.
- **Halaman melebar di HP**: tabel keranjang (~400px) memaksa halaman
  melewati viewport → kolom Harga disembunyikan di HP + panel boleh menyusut.

Semua perbaikan di atas hijau sebelum diserahkan — 33/33 tes + verifikasi
live di HP dan PC.

## 📚 Riset

Ringkasan riset fitur POS + inventory standar (RetailPOS Studio, KasirPOS,
PosDad, SpotsPOS) ada di [`SPEC.md`](SPEC.md) bagian 1–2: setiap pergerakan
stok adalah catatan, peringatan stok menipis per produk, SKU + harga beli/jual,
diskon + kembalian di kasir, dan laporan penjualan harian.

---

*Dibangun 2026-12-11 — Flask + SQLite, tanpa Docker, tanpa build step.*
