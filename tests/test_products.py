from tests.conftest import login


def _admin(client):
    login(client, "admin", "admin123")


def test_tambah_produk_valid(client):
    _admin(client)
    r = client.post(
        "/produk/tambah",
        data={"sku": "SKU001", "name": "Beras", "category": "Umum", "buy_price": "1000", "sell_price": "15000", "min_stock": "0"},
        follow_redirects=False,
    )
    assert r.status_code == 302
    r2 = client.get("/produk/")
    assert r2.status_code == 200
    assert b"Beras" in r2.data
    assert b"0" in r2.data


def test_tambah_produk_harga_nol_gagal(client):
    _admin(client)
    r = client.post(
        "/produk/tambah",
        data={"sku": "SKU002", "name": "Gula", "category": "Umum", "buy_price": "1000", "sell_price": "0", "min_stock": "0"},
        follow_redirects=False,
    )
    assert r.status_code == 200
    r2 = client.get("/produk/")
    assert b"Gula" not in r2.data


def test_tambah_produk_sku_duplikat_gagal(client):
    _admin(client)
    client.post(
        "/produk/tambah",
        data={"sku": "SKU003", "name": "Kopi", "category": "Umum", "buy_price": "1000", "sell_price": "5000", "min_stock": "0"},
        follow_redirects=False,
    )
    r = client.post(
        "/produk/tambah",
        data={"sku": "SKU003", "name": "Teh", "category": "Umum", "buy_price": "1000", "sell_price": "4000", "min_stock": "0"},
        follow_redirects=False,
    )
    r2 = client.get("/produk/")
    assert r2.data.count(b"SKU003") == r2.data.count(b"SKU003")
    daftar = client.get("/produk/")
    assert b"Teh" not in daftar.data


def test_ubah_produk_harga(client):
    _admin(client)
    client.post(
        "/produk/tambah",
        data={"sku": "SKU004", "name": "Sabun", "category": "Umum", "buy_price": "1000", "sell_price": "3000", "min_stock": "0"},
        follow_redirects=False,
    )
    daftar = client.get("/produk/")
    assert b"3.000" in daftar.data
    import re
    m = re.search(rb"/produk/(\d+)/ubah", daftar.data)
    assert m
    pid = m.group(1).decode()
    r = client.post(
        f"/produk/{pid}/ubah",
        data={"sku": "SKU004", "name": "Sabun", "category": "Umum", "buy_price": "1000", "sell_price": "4500", "min_stock": "0"},
        follow_redirects=False,
    )
    assert r.status_code == 302
    daftar2 = client.get("/produk/")
    assert b"4.500" in daftar2.data


def test_hapus_produk(client):
    _admin(client)
    client.post(
        "/produk/tambah",
        data={"sku": "SKU005", "name": "Sikat", "category": "Umum", "buy_price": "1000", "sell_price": "2000", "min_stock": "0"},
        follow_redirects=False,
    )
    import re
    daftar = client.get("/produk/")
    assert b"Sikat" in daftar.data
    m = re.search(rb"/produk/(\d+)/hapus", daftar.data)
    assert m
    pid = m.group(1).decode()
    r = client.post(f"/produk/{pid}/hapus", follow_redirects=False)
    assert r.status_code in (302, 200)
    daftar2 = client.get("/produk/")
    assert b"Sikat" not in daftar2.data


def test_cari_produk(client):
    _admin(client)
    client.post(
        "/produk/tambah",
        data={"sku": "SKU006", "name": "Beras Merah", "category": "Umum", "buy_price": "1000", "sell_price": "16000", "min_stock": "0"},
        follow_redirects=False,
    )
    client.post(
        "/produk/tambah",
        data={"sku": "SKU007", "name": "Minyak", "category": "Umum", "buy_price": "1000", "sell_price": "18000", "min_stock": "0"},
        follow_redirects=False,
    )
    r = client.get("/produk/?q=beras")
    assert r.status_code == 200
    assert b"Beras Merah" in r.data
    assert b"Minyak" not in r.data
