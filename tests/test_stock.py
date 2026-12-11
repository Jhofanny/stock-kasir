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


def _admin(client):
    login(client, "admin", "admin123")


def test_stok_masuk_riwayat(app, client):
    _admin(client)
    pid = _add_product(app)
    r = client.post("/produk/stok/masuk", data={"product_id": pid, "qty": 10, "note": "awal"})
    assert r.status_code in (200, 302)
    conn = sqlite3.connect(app.config["DATABASE"])
    assert current_stock(conn, pid) == 10
    conn.close()
    r = client.get("/produk/stok")
    assert r.status_code == 200
    assert b"10" in r.data


def test_stok_keluar(app, client):
    _admin(client)
    pid = _add_product(app)
    client.post("/produk/stok/masuk", data={"product_id": pid, "qty": 10, "note": ""})
    r = client.post("/produk/stok/keluar", data={"product_id": pid, "qty": 4, "note": ""})
    assert r.status_code in (200, 302)
    conn = sqlite3.connect(app.config["DATABASE"])
    assert current_stock(conn, pid) == 6
    conn.close()


def test_stok_keluar_melebihi(app, client):
    _admin(client)
    pid = _add_product(app)
    client.post("/produk/stok/masuk", data={"product_id": pid, "qty": 10, "note": ""})
    r = client.post("/produk/stok/keluar", data={"product_id": pid, "qty": 99, "note": ""})
    assert r.status_code in (400, 200, 302)
    conn = sqlite3.connect(app.config["DATABASE"])
    assert current_stock(conn, pid) == 10
    conn.close()


def test_sesuaikan_stok(app, client):
    _admin(client)
    pid = _add_product(app)
    client.post("/produk/stok/masuk", data={"product_id": pid, "qty": 10, "note": ""})
    r = client.post("/produk/stok/sesuaikan", data={"product_id": pid, "stok_baru": 3, "note": "koreksi"})
    assert r.status_code in (200, 302)
    conn = sqlite3.connect(app.config["DATABASE"])
    assert current_stock(conn, pid) == 3
    rows = conn.execute(
        "SELECT type FROM stock_movements WHERE product_id=? AND type='adjust'", (pid,)
    ).fetchall()
    conn.close()
    assert len(rows) >= 1


def test_kasir_tidak_boleh_stok_masuk(app, client):
    _admin(client)
    pid = _add_product(app)
    client.get("/logout")
    login(client, "kasir", "kasir123")
    r = client.post("/produk/stok/masuk", data={"product_id": pid, "qty": 10, "note": ""})
    assert r.status_code == 302
    conn = sqlite3.connect(app.config["DATABASE"])
    assert current_stock(conn, pid) == 0
    conn.close()
