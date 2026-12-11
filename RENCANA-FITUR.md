# Rencana Fitur KasirStok — Proper & Kompleks

_Disusun 2026-12-11. Ide gabungan Muse + Claude Sonnet 5.5 (ThirtyStore, 824 token: 304 masuk + 520 keluar)._
_Status: DISIMPAN dulu — fokus saat ini adalah membenahi KasirStok yang sudah ada._
_Aplikasi saat ini: login admin/kasir, dashboard, produk CRUD (SKU, kategori, harga beli/jual), stok masuk/keluar/penyesuaian + riwayat, POS (keranjang, diskon, tunai + kembalian, struk), laporan harian + laba kotor + stok menipis, riwayat transaksi. Live di https://tesproduk.my.id/._

## Fase 1 — Paling terasa di toko (prioritas pertama)

- [ ] **Parkir transaksi** — simpan keranjang sementara, layani pelanggan lain dulu.
- [ ] **Scan barcode** — scan produk pakai kamera HP, tidak perlu ketik/cari.
- [ ] **Retur & batal transaksi** — kembalikan barang, uang dan stok tercatat rapi.
- [ ] **Bayar non-tunai** — QRIS, transfer, atau gabungan tunai + transfer.
- [ ] **Hak akses rapi** — kasir boleh lihat laporan (tanpa laba kotor), tapi tidak bisa ubah harga/stok.
- [ ] **Pengaturan toko** — nama, logo, alamat toko tampil di struk.

## Fase 2 — Stok & supplier

- [ ] **Pembelian & pemasok** — pesan barang, catat barang masuk, utang ke supplier.
- [ ] **Stok opname** — cocokkan stok sistem dengan stok fisik di rak.
- [ ] **Satuan & konversi** — jual per dus, pak, atau eceran tanpa hitung manual.
- [ ] **Kedaluwarsa per batch** — barang mendekati kedaluwarsa langsung ketahuan.
- [ ] **Piutang pelanggan** — jual bon/kasbon, catat siapa utang berapa.

## Fase 3 — Keuangan & pelanggan

- [ ] **Biaya operasional** — listrik, sewa, gaji dicatat, jadi ketahuan laba bersih (bukan cuma laba kotor).
- [ ] **Shift & tutup kas** — cocokkan uang laci dengan transaksi, ketahuan kalau ada selisih.
- [ ] **Laporan tren** — bandingkan penjualan minggu/bulan ini dengan sebelumnya.
- [ ] **Export Excel/PDF** — laporan bisa diunduh dan dikasih ke pembukuan.
- [ ] **Member & poin** — pelanggan setia dapat poin, balik belanja lagi.
- [ ] **Kirim struk via WhatsApp** — struk langsung terkirim ke HP pelanggan.

## Fase 4 — Proper secara teknis

- [ ] **Backup otomatis** — database tersimpan otomatis, bisa dipulihkan kalau rusak.
- [ ] **Audit log** — tercatat siapa ubah harga/stok dan kapan.
- [ ] **Cetak thermal** — struk langsung ke printer kecil, bukan cuma print browser.
- [ ] **Mode offline** — tetap bisa jualan kalau internet mati, sinkron nanti.

## Catatan keputusan (menunggu user)

- Laporan untuk kasir: buka akses baca (tanpa laba kotor) ATAU sembunyikan menu Laporan untuk kasir — belum diputuskan user (2026-12-11).
- Menu hamburger HP: mockup sudah ditunjukkan (`shots-redesign-modern/mockup-hamburger-*.png`), belum diputuskan user.
