"""Repro: checkout persis seperti yang dikirim browser (product_id STRING)."""
import sqlite3, sys, tempfile, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app
from models import create_user, now_wib
import uuid

tmp = tempfile.mkdtemp()
db = os.path.join(tmp, "repro.db")
app = create_app(db)
app.config.update(TESTING=True, SECRET_KEY="tes")
conn = sqlite3.connect(db)
create_user(conn, "admin", "admin123", "admin", "Admin")
cur = conn.execute(
    "INSERT INTO products (sku, name, category, buy_price, sell_price, min_stock, created_at) "
    "VALUES (?,?,?,?,?,?,?)",
    ("TST-" + uuid.uuid4().hex[:8], "Air Mineral", "Minuman", 3000, 4000, 0, now_wib()),
)
pid = cur.lastrowid
conn.commit(); conn.close()

client = app.test_client()
client.post("/login", data={"username": "admin", "password": "admin123"})
client.post("/produk/stok/masuk", data={"product_id": pid, "qty": 10, "note": ""})

# 1) seperti browser: product_id STRING
r = client.post("/kasir/checkout", json={"items": [{"product_id": str(pid), "qty": 2}], "discount": 0, "paid": 10000})
print("STRING product_id ->", r.status_code, r.get_json())
# 2) seperti tes lama: product_id INT
r2 = client.post("/kasir/checkout", json={"items": [{"product_id": pid, "qty": 2}], "discount": 0, "paid": 10000})
print("INT product_id    ->", r2.status_code, r2.get_json())
