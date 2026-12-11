from flask import Blueprint, request, jsonify, session, render_template
from app import login_required
from models import get_db, current_stock, record_movement, next_invoice, now_wib

pos = Blueprint('pos', __name__, url_prefix='/kasir')


def _role_ok():
    return session.get('role') in ('admin', 'kasir')


@pos.route('/')
@login_required
def index():
    if not _role_ok():
        return "Forbidden", 403
    q = (request.args.get('q') or '').strip()
    conn = get_db()
    try:
        if q:
            rows = conn.execute(
                "SELECT * FROM products WHERE stock_cache > 0 "
                "AND (name LIKE ? OR sku LIKE ?) ORDER BY name",
                (f"%{q}%", f"%{q}%")
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM products WHERE stock_cache > 0 ORDER BY name"
            ).fetchall()
        products = [dict(r) for r in rows]
    finally:
        conn.close()
    return render_template('pos.html', products=products, q=q)


@pos.route('/checkout', methods=['POST'])
@login_required
def checkout():
    if not _role_ok():
        return jsonify({"ok": False, "error": "Forbidden"}), 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False, "error": "Data tidak valid"}), 400

    items = data.get('items')
    discount = data.get('discount', 0)
    paid = data.get('paid', 0)

    conn = get_db()
    try:
        conn.execute("BEGIN IMMEDIATE")

        if not isinstance(items, list) or not items:
            raise ValueError("Item kosong")
        if not isinstance(discount, int) or isinstance(discount, bool):
            raise ValueError("Diskon tidak valid")
        if not isinstance(paid, int) or isinstance(paid, bool):
            raise ValueError("Pembayaran tidak valid")

        cashier_id = session.get('user_id') or session.get('id')
        # Gabungkan baris produk yang sama dulu, supaya cek stok memakai
        # TOTAL qty per produk (bukan per baris) — cegah stok minus.
        # Terima juga product_id/qty berupa string angka, karena browser
        # mengirim data-id dari HTML sebagai string.
        aggregated = {}
        for it in items:
            if not isinstance(it, dict):
                raise ValueError("Data tidak valid")
            pid = it.get('product_id')
            qty = it.get('qty')
            if isinstance(pid, str):
                try:
                    pid = int(pid)
                except ValueError:
                    pass
            if isinstance(qty, str):
                try:
                    qty = int(qty)
                except ValueError:
                    pass
            if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
                raise ValueError("Qty tidak valid")
            if not isinstance(pid, int) or isinstance(pid, bool):
                raise ValueError("Produk tidak valid")
            aggregated[pid] = aggregated.get(pid, 0) + qty

        subtotal = 0
        resolved = []
        for pid, qty in aggregated.items():
            prod = conn.execute(
                "SELECT id, name, sell_price FROM products WHERE id = ?", (pid,)
            ).fetchone()
            if prod is None:
                raise ValueError(f"Produk {pid} tidak ditemukan")
            stok = current_stock(conn, pid)
            if stok < qty:
                raise ValueError(f"Stok {prod['name']} tidak cukup (tersedia {stok})")
            price = int(prod['sell_price'])
            subtotal += price * qty
            resolved.append((pid, prod['name'], price, qty))

        if discount < 0 or discount >= subtotal:
            raise ValueError("Diskon tidak valid")
        total = subtotal - discount
        if paid < total:
            raise ValueError("Pembayaran kurang")

        change = paid - total
        invoice = next_invoice(conn)

        cur = conn.execute(
            "INSERT INTO sales (invoice, cashier_id, subtotal, discount, total, paid, change, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (invoice, cashier_id, subtotal, discount, total, paid, change, now_wib())
        )
        sale_id = cur.lastrowid

        for pid, name, price, qty in resolved:
            conn.execute(
                "INSERT INTO sale_items (sale_id, product_id, name, price, qty, line_total) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (sale_id, pid, name, price, qty, price * qty)
            )
            record_movement(conn, pid, 'sale', -qty, f"Invoice {invoice}", sale_id, cashier_id)

        conn.commit()
        return jsonify({
            "ok": True,
            "sale_id": sale_id,
            "invoice": invoice,
            "total": total,
            "paid": paid,
            "change": change
        })
    except ValueError as e:
        conn.rollback()
        return jsonify({"ok": False, "error": str(e)}), 400
    except Exception as e:
        conn.rollback()
        return jsonify({"ok": False, "error": str(e) or "Terjadi kesalahan"}), 400
    finally:
        conn.close()


@pos.route('/struk/<int:sale_id>')
@login_required
def struk(sale_id):
    conn = get_db()
    try:
        sale = conn.execute(
            "SELECT s.*, u.username AS kasir FROM sales s "
            "LEFT JOIN users u ON u.id = s.cashier_id WHERE s.id = ?",
            (sale_id,)
        ).fetchone()
        if sale is None:
            return "Not found", 404
        items = conn.execute(
            "SELECT * FROM sale_items WHERE sale_id = ? ORDER BY id", (sale_id,)
        ).fetchall()
        return render_template('receipt.html', sale=dict(sale),
                               items=[dict(i) for i in items])
    finally:
        conn.close()


@pos.route('/transaksi')
@login_required
def transaksi():
    detail_id = request.args.get('id', type=int)
    conn = get_db()
    try:
        sales = conn.execute(
            "SELECT s.*, u.username AS kasir FROM sales s "
            "LEFT JOIN users u ON u.id = s.cashier_id "
            "ORDER BY s.id DESC LIMIT 50"
        ).fetchall()
        sale = None
        items = []
        if detail_id:
            row = conn.execute(
                "SELECT s.*, u.username AS kasir FROM sales s "
                "LEFT JOIN users u ON u.id = s.cashier_id WHERE s.id = ?",
                (detail_id,)
            ).fetchone()
            if row:
                sale = dict(row)
                items = [dict(i) for i in conn.execute(
                    "SELECT * FROM sale_items WHERE sale_id = ? ORDER BY id",
                    (detail_id,)
                ).fetchall()]
        return render_template('transactions.html',
                               sales=[dict(s) for s in sales],
                               sale=sale, items=items)
    finally:
        conn.close()
