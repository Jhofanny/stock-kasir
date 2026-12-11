"""Jalankan KasirStok secara lokal.

Pakai:
    python run.py            # pakai instance/kasirstok.db
    python run.py --seed     # isi data demo dulu (admin/KEWjpFCVn62E, kasir/8aDlE1wAf7Fk)
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", action="store_true",
                        help="isi data demo sebelum jalan")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()

    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "instance", "kasirstok.db")
    if args.seed:
        import seed
        seed.seed(db_path)
    app = create_app(db_path)
    print("KasirStok jalan di http://127.0.0.1:%d (login: admin/KEWjpFCVn62E)" % args.port)
    app.run(host="127.0.0.1", port=args.port, debug=True)


if __name__ == "__main__":
    main()
