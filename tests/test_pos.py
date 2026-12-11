import sqlite3
import uuid
import pytest
from models import current_stock, now_wib
from tests.conftest import login


def _add_product(app, name="Barang", price=5000, buy=4000):
    conn = sqlite3.connect(app.config["DATABASE"])
    cur = conn.execute(
        "INSERT INTO products (sku, name, category, buy_price, sell_price, min_stock, created_at) "
        "VALUES (?,?,?,?,?,?,?)",
        ("TST-" + uuid.uuid4().hex[:8], name, "Umum", buy, price, 0, now_wib()),
    )
    pid = cur.lastrowid
    conn.commit()
    conn.close()
    return pid


def _stok_10(app, client):
    login(client, "admin", "admin123")
    pid = _add_product(app)
    client.post("/produk/stok/masuk", data={"product_id": pid, "qty": 10, "note": ""})
    return pid


def _sales_count(app):
    conn = sqlite3.connect(app.config["DATABASE"])
    n = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
    conn.close()
    return n


def test_checkout_tunai_pass(app, client):
    pid = _stok_10(app, client)
    r = client.post("/kasir/checkout", json={"items": [{"product_id": pid, "qty": 2}], "discount": 0, "paid": 10000})
    assert r.status_code == 200
    d = r.get_json()
    assert d["ok"] is True
    assert d["total"] == 10000
    assert d["change"] == 0
    conn = sqlite3.connect(app.config["DATABASE"])
    assert current_stock(conn, pid) == 8
    conn.close()


def test_checkout_diskon_change(app, client):
    pid = _stok_10(app, client)
    r = client.post("/kasir/checkout", json={"items": [{"product_id": pid, "qty": 2}], "discount": 2000, "paid": 10000})
    assert r.status_code == 200
    d = r.get_json()
    assert d["ok"] is True
    assert d["total"] == 8000
    assert d["change"] == 2000


def test_checkout_bayar_kurang(app, client):
    pid = _stok_10(app, client)
    r = client.post("/kasir/checkout", json={"items": [{"product_id": pid, "qty": 2}], "discount": 0, "paid": 5000})
    assert r.status_code == 400
    conn = sqlite3.connect(app.config["DATABASE"])
    assert current_stock(conn, pid) == 10
    conn.close()


def test_checkout_melebihi_stok_atomik(app, client):
    pid = _stok_10(app, client)
    before = _sales_count(app)
    r = client.post("/kasir/checkout", json={"items": [{"product_id": pid, "qty": 50}], "discount": 0, "paid": 999999})
    assert r.status_code == 400
    assert _sales_count(app) == before
    conn = sqlite3.connect(app.config["DATABASE"])
    assert current_stock(conn, pid) == 10
    conn.close()


def test_checkout_lalu_struk(app, client):
    pid = _stok_10(app, client)
    r = client.post("/kasir/checkout", json={"items": [{"product_id": pid, "qty": 2}], "discount": 0, "paid": 10000})
    d = r.get_json()
    sid = d["sale_id"]
    r2 = client.get(f"/kasir/struk/{sid}")
    assert r2.status_code == 200
    assert d["invoice"].encode() in r2.data


def test_kasir_boleh_checkout(app, client):
    pid = _stok_10(app, client)
    client.get("/logout")
    login(client, "kasir", "kasir123")
    r = client.post("/kasir/checkout", json={"items": [{"product_id": pid, "qty": 1}], "discount": 0, "paid": 10000})
    assert r.status_code == 200
    assert r.get_json()["ok"] is True


def test_checkout_product_id_string_dari_browser(app, client):
    # Browser mengirim product_id sebagai STRING (data-id HTML).
    # Dulu: 400 "Produk tidak valid". Sekarang harus lolos.
    pid = _stok_10(app, client)
    r = client.post("/kasir/checkout", json={"items": [{"product_id": str(pid), "qty": 2}], "discount": 0, "paid": 10000})
    assert r.status_code == 200
    assert r.get_json()["ok"] is True


def test_checkout_produk_ganda_tidak_bikin_stok_minus(app, client):
    # Produk sama dikirim 2 baris (6 + 6) padahal stok cuma 10:
    # harus ditolak, dan tidak ada penjualan tercatat.
    pid = _stok_10(app, client)
    r = client.post("/kasir/checkout", json={
        "items": [{"product_id": pid, "qty": 6}, {"product_id": pid, "qty": 6}],
        "discount": 0, "paid": 999999})
    assert r.status_code == 400
    assert "tidak cukup" in r.get_json()["error"]
    assert _sales_count(app) == 0
