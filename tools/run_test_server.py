"""Server tes lokal untuk verifikasi redesign — DB TERPISAH, jangan sentuh
instance/kasirstok.db. Seed demo baru tiap jalan."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import seed  # noqa: E402
from app import create_app  # noqa: E402

DB = os.path.expanduser("~/workspace/.tmp/kasir-redesign/kasirstok-test.db")
os.makedirs(os.path.dirname(DB), exist_ok=True)
if os.path.exists(DB):
    os.remove(DB)
seed.seed(DB)
app = create_app(DB)
print("TEST SERVER http://127.0.0.1:5000 (db: %s)" % DB, flush=True)
app.run(host="127.0.0.1", port=5000, debug=False)
