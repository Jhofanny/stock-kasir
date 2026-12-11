# SPEC — KasirStok: Kasir + Stok Barang (Satu Aplikasi)

## 1. Gambaran
- Aplikasi web untuk toko kecil: kasir (POS) + manajemen stok dalam SATU aplikasi.
- Bahasa antarmuka: Bahasa Indonesia.
- Stack: Python 3.12, Flask 3.1, SQLite (modul `sqlite3` bawaan, TANPA ORM), Jinja2,
  CSS vanilla + JavaScript vanilla (tanpa framework, tanpa CDN, tanpa build step).
- Uang dalam bilangan bulat rupiah (integer). JANGAN pakai float untuk uang.
- Zona waktu: Asia/Jakarta (WIB). Tanggal transaksi disimpan sebagai teks ISO
  `YYYY-MM-DD HH:MM:SS` waktu lokal.
- Semua kode harus jalan dengan `pytest` dan `flask` saja (lihat `requirements.txt`).
- Struktur flat (tanpa package bersarang): `app.py`, `models.py`,
  `routes_products.py`, `routes_pos.py`, `routes_reports.py`, `seed.py`,
  `static/style.css`, `static/app.js`, `templates/*.html`, `tests/`.

## 2. Model data (SQLite)

### users
- `id INTEGER PRIMARY KEY`, `username TEXT UNIQUE NOT NULL`,
  `password_hash TEXT NOT NULL` (Werkzeug `generate_password_hash`),
  `role TEXT NOT NULL` (`admin` atau `kasir`), `name TEXT NOT NULL`,
  `created_at TEXT NOT NULL`.
- Akun demo (dibuat `seed.py`): admin / `KEWjpFCVn62E` (role admin),
  kasir / `8aDlE1wAf7Fk` (role kasir).

### products
- `id INTEGER PRIMARY KEY`, `sku TEXT UNIQUE NOT NULL` (mis. `PRD-001`),
  `name TEXT NOT NULL`, `category TEXT NOT NULL`,
  `buy_price INTEGER NOT NULL` (>= 0), `sell_price INTEGER NOT NULL` (> 0),
  `stock_cache INTEGER NOT NULL DEFAULT 0` (cache tampilan, BUKAN sumber kebenaran),
  `min_stock INTEGER NOT NULL DEFAULT 5` (ambang peringatan stok menipis),
  `image TEXT` (nama file gambar placeholder, boleh kosong),
  `created_at TEXT NOT NULL`.
- Validasi: `sell_price >= buy_price` tidak wajib, tapi `sell_price > 0`.

### stock_movements (BUKU BESAR — sumber kebenaran stok)
- `id INTEGER PRIMARY KEY`, `product_id INTEGER NOT NULL REFERENCES products(id)`,
  `type TEXT NOT NULL` (`in` | `out` | `sale` | `adjust`),
  `qty INTEGER NOT NULL` (positif untuk `in`, negatif untuk `out`/`sale`,
  positif/negatif untuk `adjust`), `note TEXT`, `ref_id INTEGER` (id transaksi
  terkait, mis. id sale; boleh NULL), `created_at TEXT NOT NULL`,
  `created_by INTEGER REFERENCES users(id)`.
- Stok asli produk = `SUM(qty)` dari `stock_movements` untuk produk itu.
- `stock_cache` di `products` hanya cache: di-update DALAM transaksi DB yang sama
  dengan insert movement. Jangan pernah ubah `stock_cache` tanpa movement.

### sales
- `id INTEGER PRIMARY KEY`, `invoice TEXT UNIQUE NOT NULL` (mis. `INV-20261211-0001`,
  urut per hari), `cashier_id INTEGER NOT NULL REFERENCES users(id)`,
  `subtotal INTEGER NOT NULL`, `discount INTEGER NOT NULL DEFAULT 0`
  (rupiah, 0 <= discount < subtotal), `total INTEGER NOT NULL`,
  `paid INTEGER NOT NULL` (tunai dibayar, wajib >= total),
  `change INTEGER NOT NULL` (paid - total), `created_at TEXT NOT NULL`.

### sale_items
- `id INTEGER PRIMARY KEY`, `sale_id INTEGER NOT NULL REFERENCES sales(id)`,
  `product_id INTEGER NOT NULL REFERENCES products(id)`,
  `name TEXT NOT NULL` (snapshot nama saat jual), `price INTEGER NOT NULL`
  (snapshot harga jual saat transaksi), `qty INTEGER NOT NULL` (> 0),
  `line_total INTEGER NOT NULL` (price * qty).

## 3. Fungsi di models.py (tanda tangan WAJIB diikuti modul lain)
- `init_db(db_path)` — buat semua tabel bila belum ada (CREATE TABLE IF NOT EXISTS).
- `get_db()` — koneksi sqlite3 per request (disimpan di `flask.g`, `row_factory = sqlite3.Row`).
- `close_db(e=None)` — tutup koneksi.
- `current_stock(conn, product_id) -> int` — `SELECT COALESCE(SUM(qty),0) FROM stock_movements WHERE product_id=?`.
- `record_movement(conn, product_id, type, qty, note, ref_id, user_id)` — insert satu
  movement DAN update `products.stock_cache = stock_cache + qty` dalam koneksi yang sama.
  Jangan commit di sini; caller yang commit.
- `create_user(conn, username, password, role, name)` — hash password, insert user.
- `verify_user(conn, username, password) -> dict|None` — cek hash, kembalikan row user.
- `next_invoice(conn) -> str` — `INV-YYYYMMDD-XXXX` urut per hari.
- Semua fungsi menerima `conn` sebagai parameter pertama (kecuali `init_db`).

## 4. Modul aplikasi
- `app.py`: `create_app(db_path=None)` (Flask factory; default DB
  `instance/kasirstok.db`), register blueprint, `login_required` dan
  `role_required('admin')` decorator, route `/` (redirect ke dashboard),
  `/login` (GET form + POST), `/logout` (POST), `/dashboard` (GET, login wajib).
  Dashboard menampilkan: penjualan hari ini (total Rp + jumlah transaksi),
  jumlah produk stok menipis, 5 produk terlaris 7 hari terakhir, 5 transaksi terakhir.
- `routes_products.py` blueprint `products` (prefix `/produk`):
  GET `/` (daftar + cari `?q=` + filter kategori), GET/POST `/tambah` (admin),
  GET/POST `/<id>/ubah` (admin), POST `/<id>/hapus` (admin, tolak bila produk
  pernah terjual), GET `/stok` (riwayat pergerakan + form), POST `/stok/masuk`,
  POST `/stok/keluar`, POST `/stok/sesuaikan` (admin semua; kasir hanya boleh
  LIHAT daftar dan riwayat).
- `routes_pos.py` blueprint `pos` (prefix `/kasir`):
  GET `/` (halaman POS: cari produk + keranjang), POST `/checkout` (JSON:
  `items: [{product_id, qty}]`, `discount`, `paid`) — ATOMIK: validasi stok
  (stok tidak boleh minus), insert sale + sale_items + movements tipe `sale`,
  update cache, commit; gagal = rollback penuh + error JSON.
  GET `/struk/<sale_id>` (halaman struk siap cetak), GET `/transaksi`
  (riwayat transaksi + detail per transaksi).
- `routes_reports.py` blueprint `reports` (prefix `/laporan`, admin saja):
  GET `/` (ringkasan: pilih tanggal, total penjualan, total transaksi, laba kotor
  = sum((sell-buy)*qty)), GET `/harian` (tabel penjualan per hari 30 hari terakhir),
  GET `/stok-menipis` (produk dengan stok <= min_stock).
- `seed.py`: `seed(db_path)` — isi demo: 2 user + 12 produk (kategori: Sembako,
  Minuman, Camilan, ATK) + stok awal via movements + 3 transaksi contoh kemarin.
  Dijalankan via `python seed.py`.

## 5. Template (Jinja2, extends `base.html`)
- `base.html`: sidebar navigasi (Dashboard, Kasir, Produk, Stok, Transaksi, Laporan,
  Keluar), blok konten, flash message.
- `login.html`, `dashboard.html`, `products.html`, `product_form.html`,
  `stock.html`, `pos.html`, `receipt.html`, `transactions.html`, `reports.html`.
- Semua template memakai `url_for`, TANPA inline `onclick`/`onsubmit`
  (CSP aman), TANPA style inline.

## 6. Desain (brand sheet — WAJIB diikuti CSS)
- Nama aplikasi: **KasirStok**. Suara: praktis, hangat, untuk pemilik toko kecil.
- Warna (CSS variables): `--ink: #0F172A`, `--primary: #0E7A5F` (hijau zamrud),
  `--primary-dark: #0A5C48`, `--accent: #F59E0B` (amber), `--danger: #DC2626`,
  `--bg: #F4F6F5`, `--surface: #FFFFFF`, `--muted: #64748B`, `--border: #E2E8F0`.
- Font: system stack (`-apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial`).
- Elemen khas: kartu statistik dengan garis aksen kiri tebal; halaman struk
  bermotif struk kertas (garis putus-putus); tombol utama hijau zamrud, aksi
  bahaya merah. Transisi 150–250ms ease-out. Hormati `prefers-reduced-motion`.
- Responsif: sidebar jadi topbar di bawah 768px; grid POS jadi 1 kolom di HP;
  tabel dibungkus agar bisa scroll horizontal di dalam kartu (halaman TIDAK
  boleh overflow horizontal di 390px maupun 1440px).
- Foto produk: placeholder huruf awal nama produk dalam kotak berwarna
  (tanpa file gambar eksternal).

## 7. Aturan keamanan & kebenaran
- Semua route kecuali `/login` wajib login (session Flask, `SECRET_KEY` dari
  env `KASIRSTOK_SECRET` atau default dev).
- Role kasir: boleh POS + lihat produk/stok/transaksi. TIDAK boleh tambah/ubah/
  hapus produk, stok masuk/keluar/sesuai, atau buka laporan.
- Checkout: tolak bila `paid < total`, `qty <= 0`, produk tidak ada, atau stok
  kurang. Semua dalam SATU transaksi DB (`BEGIN IMMEDIATE` + commit/rollback).
- Jangan pernah tampilkan password hash. Jangan log kredensial.
- Format rupiah: `Rp 12.500` (titik ribuan). Helper Jinja `rupiah(n)`.

## 8. Tes (pytest, di `tests/`, WAJIB hijau)
- `conftest.py`: fixture app + client dengan DB sementara (tmp_path), seed user demo.
- `test_auth.py`: login benar/salah, halaman tanpa login dialihkan, kasir ditolak
  masuk laporan.
- `test_products.py`: tambah/ubah/hapus produk, validasi harga, cari produk.
- `test_stock.py`: stok masuk/keluar/sesuai mengubah `current_stock` dan tercatat
  di riwayat; stok tidak boleh minus lewat keluar.
- `test_pos.py`: checkout tunai sukses + kembalian benar + stok berkurang atomik;
  checkout stok kurang GAGAL dan stok tetap; checkout bayar kurang GAGAL.
- `test_reports.py`: laporan harian menghitung total benar; stok menipis muncul.
