import os
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

from flask import g
from werkzeug.security import generate_password_hash, check_password_hash

WIB = ZoneInfo("Asia/Jakarta")


def now_wib() -> str:
    """Waktu lokal Asia/Jakarta dalam format ISO 'YYYY-MM-DD HH:MM:SS'."""
    return datetime.now(WIB).strftime("%Y-%m-%d %H:%M:%S")


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,
    name TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    sku TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    buy_price INTEGER NOT NULL,
    sell_price INTEGER NOT NULL,
    stock_cache INTEGER NOT NULL DEFAULT 0,
    min_stock INTEGER NOT NULL DEFAULT 5,
    image TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS stock_movements (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    type TEXT NOT NULL,
    qty INTEGER NOT NULL,
    note TEXT,
    ref_id INTEGER,
    created_at TEXT NOT NULL,
    created_by INTEGER REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY,
    invoice TEXT UNIQUE NOT NULL,
    cashier_id INTEGER NOT NULL REFERENCES users(id),
    subtotal INTEGER NOT NULL,
    discount INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL,
    paid INTEGER NOT NULL,
    change INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sale_items (
    id INTEGER PRIMARY KEY,
    sale_id INTEGER NOT NULL REFERENCES sales(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    name TEXT NOT NULL,
    price INTEGER NOT NULL,
    qty INTEGER NOT NULL,
    line_total INTEGER NOT NULL
);
"""


def init_db(db_path):
    """Buat folder (jika perlu), konek sqlite3, buat semua tabel, commit, tutup."""
    folder = os.path.dirname(os.path.abspath(db_path))
    if folder:
        os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def get_db():
    """Koneksi SQLite per-request disimpan di flask.g['db']."""
    if "db" not in g:
        db_path = os.environ.get("DATABASE") or _get_database_path()
        folder = os.path.dirname(os.path.abspath(db_path))
        if folder:
            os.makedirs(folder, exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def _get_database_path():
    """Ambil path DB dari app.config['DATABASE'] (fallback instance/app.db)."""
    from flask import current_app
    path = current_app.config["DATABASE"]
    if not os.path.isabs(path):
        base = current_app.instance_path or os.path.join(os.getcwd(), "instance")
        path = os.path.join(base, path)
    return path


def close_db(e=None):
    """Tutup koneksi DB yang tersimpan di flask.g (jika ada)."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def current_stock(conn, product_id) -> int:
    """Total stok dari akumulasi stock_movements untuk produk."""
    row = conn.execute(
        "SELECT COALESCE(SUM(qty), 0) AS total FROM stock_movements WHERE product_id = ?",
        (product_id,),
    ).fetchone()
    # Pakai indeks [0] supaya tetap jalan walau koneksi tanpa row_factory.
    return int(row[0]) if row is not None else 0


def record_movement(conn, product_id, type, qty, note, ref_id, user_id):
    """Catat stock movement dan sinkronkan products.stock_cache (+qty). Tanpa commit."""
    conn.execute(
        "INSERT INTO stock_movements "
        "(product_id, type, qty, note, ref_id, created_at, created_by) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (product_id, type, qty, note, ref_id, now_wib(), user_id),
    )
    conn.execute(
        "UPDATE products SET stock_cache = stock_cache + ? WHERE id = ?",
        (qty, product_id),
    )


def create_user(conn, username, password, role, name):
    """Buat user baru dengan password ter-hash. Tanpa commit."""
    conn.execute(
        "INSERT INTO users (username, password_hash, role, name, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (username, generate_password_hash(password), role, name, now_wib()),
    )


def verify_user(conn, username, password):
    """Cek username/password; kembalikan sqlite3.Row user atau None."""
    row = conn.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
    if row is None:
        return None
    if check_password_hash(row["password_hash"], password):
        return row
    return None


def next_invoice(conn) -> str:
    """Nomor invoice berikutnya: INV-YYYYMMDD-XXXX (urut transaksi hari ini)."""
    today = datetime.now(WIB).strftime("%Y-%m-%d")
    prefix = "INV-" + today.replace("-", "") + "-"
    row = conn.execute(
        "SELECT COUNT(*) AS c FROM sales WHERE substr(created_at, 1, 10) = ?",
        (today,),
    ).fetchone()
    seq = (int(row["c"]) if row is not None else 0) + 1
    return f"{prefix}{seq:04d}"
