import sqlite3
import uuid
from datetime import datetime, timezone, timedelta
from models import now_wib
from tests.conftest import login


def _add_product(app, name, buy, price, min_stock):
    conn = sqlite3.connect(app.config["DATABASE"])
    cur = conn.execute(
        "INSERT INTO products (sku, name, category, buy_price, sell_price, min_stock, created_at) "
        "VALUES (?,?,?,?,?,?,?)",
        ("TST-" + uuid.uuid4().hex[:8], name, "Umum", buy, price, min_stock, now_wib()),
    )
    pid = cur.lastrowid
    conn.commit()
    conn.close()
    return pid


def _today_wib():
    return datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=7))).strftime("%Y-%m-%d")


def _setup(app, client):
    login(client, "admin", "admin123")
    pa = _add_product(app, "ProdukA", 4000, 5000, 5)
    pb = _add_product(app, "ProdukB", 1000, 2000, 5)
    client.post("/produk/stok/masuk", data={"product_id": pa, "qty": 20, "note": ""})
    client.post("/produk/stok/masuk", data={"product_id": pb, "qty": 2, "note": ""})
    r = client.post("/kasir/checkout", json={"items": [{"product_id": pa, "qty": 4}], "discount": 0, "paid": 20000})
    assert r.status_code == 200
    return pa, pb


def test_laporan_tanggal(app, client):
    _setup(app, client)
    today = _today_wib()
    r = client.get(f"/laporan/?tanggal={today}")
    assert r.status_code == 200
    assert b"20.000" in r.data
    assert b"4.000" in r.data


def test_laporan_harian(app, client):
    _setup(app, client)
    r = client.get("/laporan/harian")
    assert r.status_code == 200
    assert _today_wib().encode() in r.data


def test_stok_menipis(app, client):
    _setup(app, client)
    r = client.get("/laporan/stok-menipis")
    assert r.status_code == 200
    assert b"ProdukB" in r.data
    assert b"ProdukA" not in r.data


def test_kasir_laporan_redirect(app, client):
    client.get("/logout")
    login(client, "kasir", "kasir123")
    r = client.get("/laporan/")
    assert r.status_code == 302
