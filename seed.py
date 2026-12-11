import sys
import os
import sqlite3
from datetime import datetime, timedelta

import models


def _yesterday_wib():
    return datetime.now(models.WIB) - timedelta(days=1)


def seed(db_path):
    models.init_db(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute("SELECT COUNT(*) AS c FROM users")
        if cur.fetchone()["c"] > 0:
            print("Database sudah berisi data, lewati seeding.")
            return

        models.create_user(conn, "admin", "KEWjpFCVn62E", "admin", "Admin Toko")
        models.create_user(conn, "kasir", "8aDlE1wAf7Fk", "kasir", "Kasir Satu")
        admin_id = conn.execute(
            "SELECT id FROM users WHERE username = 'admin'").fetchone()["id"]

        products = [
            ("PRD-001", "Beras Premium 5kg", "Sembako", 58000, 65000, 20, 5),
            ("PRD-002", "Gula Pasir 1kg", "Sembako", 13000, 15000, 30, 10),
            ("PRD-003", "Minyak Goreng 1L", "Sembako", 35000, 39000, 15, 5),
            ("PRD-004", "Mie Instan Goreng", "Sembako", 2800, 3500, 100, 20),
            ("PRD-005", "Kopi Bubuk 165g", "Sembako", 18000, 22000, 3, 5),
            ("PRD-006", "Teh Botol 450ml", "Minuman", 4500, 5500, 40, 10),
            ("PRD-007", "Air Mineral 600ml", "Minuman", 3000, 4000, 50, 15),
            ("PRD-008", "Susu UHT Coklat 200ml", "Minuman", 5000, 6500, 8, 10),
            ("PRD-009", "Keripik Singkong 150g", "Camilan", 8000, 10000, 25, 5),
            ("PRD-010", "Biskuit Coklat", "Camilan", 7000, 9000, 2, 5),
            ("PRD-011", "Pulpen Hitam", "ATK", 2500, 3500, 60, 10),
            ("PRD-012", "Buku Tulis 38 lembar", "ATK", 4000, 5500, 35, 10),
        ]
        product_ids = {}
        for sku, name, cat, buy, sell, stock, minstok in products:
            cur = conn.execute(
                "INSERT INTO products (sku, name, category, buy_price, sell_price, stock_cache, min_stock, created_at) "
                "VALUES (?, ?, ?, ?, ?, 0, ?, ?)",
                (sku, name, cat, buy, sell, minstok, models.now_wib()),
            )
            pid = cur.lastrowid
            product_ids[sku] = pid
            models.record_movement(
                conn, pid, "in", stock, "Stok awal", None, admin_id
            )

        yesterday = _yesterday_wib()
        ydate = yesterday.strftime("%Y-%m-%d")
        yts = yesterday.strftime("%Y-%m-%d %H:%M:%S")

        def make_sale(num, items, discount, paid):
            invoice = "INV-{}-{:04d}".format(yesterday.strftime("%Y%m%d"), num)
            subtotal = 0
            rows = []
            for sku, qty in items:
                pid = product_ids[sku]
                prow = conn.execute(
                    "SELECT sell_price FROM products WHERE id = ?", (pid,)
                ).fetchone()
                price = prow["sell_price"]
                line = price * qty
                subtotal += line
                rows.append((pid, qty, price, line))
            total = subtotal - discount
            change = paid - total
            cur = conn.execute(
                "INSERT INTO sales (invoice, cashier_id, subtotal, discount, total, paid, change, "
                "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (invoice, admin_id, subtotal, discount, total, paid, change, yts),
            )
            sale_id = cur.lastrowid
            for pid, qty, price, line in rows:
                prow = conn.execute(
                    "SELECT name FROM products WHERE id = ?", (pid,)).fetchone()
                conn.execute(
                    "INSERT INTO sale_items (sale_id, product_id, name, price, qty, line_total) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (sale_id, pid, prow["name"], price, qty, line),
                )
                models.record_movement(
                    conn, pid, "sale", -qty, "Penjualan " + invoice, sale_id, admin_id
                )
                conn.execute(
                    "UPDATE stock_movements SET created_at = ? "
                    "WHERE id = (SELECT MAX(id) FROM stock_movements "
                    "WHERE ref_id = ? AND type = 'sale' AND product_id = ?)",
                    (yts, sale_id, pid),
                )
            return sale_id

        make_sale(1, [("PRD-001", 2), ("PRD-002", 3)], 0, 175000)
        make_sale(2, [("PRD-004", 5), ("PRD-006", 2)], 2000, 50000)
        make_sale(3, [("PRD-003", 1), ("PRD-007", 4)], 0, 100000)

        conn.commit()

        n_users = conn.execute("SELECT COUNT(*) c FROM users").fetchone()["c"]
        n_products = conn.execute("SELECT COUNT(*) c FROM products").fetchone()["c"]
        n_sales = conn.execute("SELECT COUNT(*) c FROM sales").fetchone()["c"]
        print("Seeding selesai: {} user, {} produk, {} transaksi contoh.".format(
            n_users, n_products, n_sales
        ))
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    db_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join("instance", "kasirstok.db")
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    seed(db_path)
