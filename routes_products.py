from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app import login_required, role_required
from models import get_db, current_stock, record_movement, now_wib

products = Blueprint('products', __name__, url_prefix='/produk')


@products.route('/')
@login_required
def index():
    conn = get_db()
    q = (request.args.get('q') or '').strip()
    kategori = (request.args.get('kategori') or '').strip()

    sql = "SELECT id, sku, name, category, buy_price, sell_price, min_stock FROM products WHERE 1=1"
    params = []
    if q:
        sql += " AND (name LIKE ? OR sku LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like])
    if kategori:
        sql += " AND category = ?"
        params.append(kategori)
    sql += " ORDER BY name COLLATE NOCASE ASC"

    rows = conn.execute(sql, params).fetchall()
    product_list = []
    for r in rows:
        product_list.append({
            'id': r['id'],
            'sku': r['sku'],
            'name': r['name'],
            'category': r['category'],
            'buy_price': r['buy_price'],
            'sell_price': r['sell_price'],
            'min_stock': r['min_stock'],
            'stock': current_stock(conn, r['id']),
        })

    cats = conn.execute(
        "SELECT DISTINCT category FROM products WHERE category IS NOT NULL AND category <> '' ORDER BY category COLLATE NOCASE ASC"
    ).fetchall()
    categories = [c['category'] for c in cats]

    return render_template('products.html', products=product_list, categories=categories, q=q, kategori=kategori)


def _parse_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


@products.route('/tambah', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def tambah():
    if request.method == 'POST':
        sku = (request.form.get('sku') or '').strip()
        name = (request.form.get('name') or '').strip()
        category = (request.form.get('category') or '').strip()
        buy_price = _parse_int(request.form.get('buy_price'))
        sell_price = _parse_int(request.form.get('sell_price'))
        min_stock = _parse_int(request.form.get('min_stock'))

        errors = []
        if not sku:
            errors.append('SKU wajib diisi.')
        if not name:
            errors.append('Nama produk wajib diisi.')
        if not category:
            errors.append('Kategori wajib diisi.')
        if buy_price is None:
            errors.append('Harga beli harus angka.')
        elif buy_price < 0:
            errors.append('Harga beli tidak boleh negatif.')
        if sell_price is None:
            errors.append('Harga jual harus angka.')
        elif sell_price <= 0:
            errors.append('Harga jual harus lebih dari 0.')
        if min_stock is None:
            errors.append('Stok minimum harus angka.')
        elif min_stock < 0:
            errors.append('Stok minimum tidak boleh negatif.')

        conn = get_db()
        if sku and not errors:
            dup = conn.execute("SELECT id FROM products WHERE sku = ?", (sku,)).fetchone()
            if dup:
                errors.append(f'SKU "{sku}" sudah digunakan.')

        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template(
                'product_form.html', mode='tambah', product=None,
                form=request.form
            )

        try:
            conn.execute(
                "INSERT INTO products (sku, name, category, buy_price, sell_price, min_stock, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (sku, name, category, buy_price, sell_price, min_stock, now_wib())
            )
            conn.commit()
            flash('Produk berhasil ditambahkan.', 'success')
            return redirect(url_for('products.index'))
        except Exception as e:
            conn.rollback()
            flash(f'Gagal menambah produk: {e}', 'error')
            return render_template(
                'product_form.html', mode='tambah', product=None,
                form=request.form
            )

    return render_template('product_form.html', mode='tambah', product=None, form={})


@products.route('/<int:pid>/ubah', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def ubah(pid):
    conn = get_db()
    product = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    if not product:
        flash('Produk tidak ditemukan.', 'error')
        return redirect(url_for('products.index'))

    if request.method == 'POST':
        name = (request.form.get('name') or '').strip()
        category = (request.form.get('category') or '').strip()
        buy_price = _parse_int(request.form.get('buy_price'))
        sell_price = _parse_int(request.form.get('sell_price'))
        min_stock = _parse_int(request.form.get('min_stock'))

        errors = []
        if not name:
            errors.append('Nama produk wajib diisi.')
        if not category:
            errors.append('Kategori wajib diisi.')
        if buy_price is None:
            errors.append('Harga beli harus angka.')
        elif buy_price < 0:
            errors.append('Harga beli tidak boleh negatif.')
        if sell_price is None:
            errors.append('Harga jual harus angka.')
        elif sell_price <= 0:
            errors.append('Harga jual harus lebih dari 0.')
        if min_stock is None:
            errors.append('Stok minimum harus angka.')
        elif min_stock < 0:
            errors.append('Stok minimum tidak boleh negatif.')

        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template(
                'product_form.html', mode='ubah', product=product,
                form=request.form
            )

        try:
            conn.execute(
                "UPDATE products SET name = ?, category = ?, buy_price = ?, sell_price = ?, min_stock = ? WHERE id = ?",
                (name, category, buy_price, sell_price, min_stock, pid)
            )
            conn.commit()
            flash('Produk berhasil diperbarui.', 'success')
            return redirect(url_for('products.index'))
        except Exception as e:
            conn.rollback()
            flash(f'Gagal memperbarui produk: {e}', 'error')
            return render_template(
                'product_form.html', mode='ubah', product=product,
                form=request.form
            )

    return render_template('product_form.html', mode='ubah', product=product, form={})


@products.route('/<int:pid>/hapus', methods=['POST'])
@login_required
@role_required('admin')
def hapus(pid):
    conn = get_db()
    product = conn.execute("SELECT id, name FROM products WHERE id = ?", (pid,)).fetchone()
    if not product:
        flash('Produk tidak ditemukan.', 'error')
        return redirect(url_for('products.index'))

    sold = conn.execute("SELECT 1 FROM sale_items WHERE product_id = ? LIMIT 1", (pid,)).fetchone()
    if sold:
        flash(f'Produk "{product["name"]}" tidak bisa dihapus karena sudah pernah terjual.', 'error')
        return redirect(url_for('products.index'))

    try:
        conn.execute("DELETE FROM products WHERE id = ?", (pid,))
        conn.commit()
        flash('Produk berhasil dihapus.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Gagal menghapus produk: {e}', 'error')
    return redirect(url_for('products.index'))


@products.route('/stok')
@login_required
def stok():
    conn = get_db()

    movements = conn.execute(
        """
        SELECT m.id, m.product_id, m.type, m.qty, m.note, m.ref_id, m.created_at,
               p.name AS product_name, p.sku AS product_sku,
               u.username AS user_name
        FROM stock_movements m
        LEFT JOIN products p ON p.id = m.product_id
        LEFT JOIN users u ON u.id = m.created_by
        ORDER BY m.id DESC
        LIMIT 50
        """
    ).fetchall()

    rows = conn.execute(
        "SELECT id, sku, name, category, min_stock FROM products ORDER BY name COLLATE NOCASE ASC"
    ).fetchall()
    product_list = []
    for r in rows:
        product_list.append({
            'id': r['id'],
            'sku': r['sku'],
            'name': r['name'],
            'category': r['category'],
            'min_stock': r['min_stock'],
            'stock': current_stock(conn, r['id']),
        })

    return render_template('stock.html', movements=movements, products=product_list)


@products.route('/stok/masuk', methods=['POST'])
@login_required
@role_required('admin')
def stok_masuk():
    conn = get_db()
    pid = _parse_int(request.form.get('product_id'))
    qty = _parse_int(request.form.get('qty'))
    note = (request.form.get('note') or '').strip()
    user_id = session.get('user_id')

    if pid is None:
        flash('Produk tidak valid.', 'error')
        return redirect(url_for('products.stok'))
    if qty is None or qty <= 0:
        flash('Qty harus angka lebih dari 0.', 'error')
        return redirect(url_for('products.stok'))

    product = conn.execute("SELECT id FROM products WHERE id = ?", (pid,)).fetchone()
    if not product:
        flash('Produk tidak ditemukan.', 'error')
        return redirect(url_for('products.stok'))

    try:
        record_movement(conn, pid, 'in', qty, note or None, None, user_id)
        conn.commit()
        flash('Stok masuk berhasil dicatat.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Gagal mencatat stok masuk: {e}', 'error')
    return redirect(url_for('products.stok'))


@products.route('/stok/keluar', methods=['POST'])
@login_required
@role_required('admin')
def stok_keluar():
    conn = get_db()
    pid = _parse_int(request.form.get('product_id'))
    qty = _parse_int(request.form.get('qty'))
    note = (request.form.get('note') or '').strip()

    user_id = session.get('user_id')

    if pid is None:
        flash('Produk tidak valid.', 'error')
        return redirect(url_for('products.stok'))
    if qty is None or qty <= 0:
        flash('Qty harus angka lebih dari 0.', 'error')
        return redirect(url_for('products.stok'))

    product = conn.execute("SELECT id FROM products WHERE id = ?", (pid,)).fetchone()
    if not product:
        flash('Produk tidak ditemukan.', 'error')
        return redirect(url_for('products.stok'))

    available = current_stock(conn, pid)
    if qty > available:
        flash(f'Stok tidak cukup. Tersedia: {available}, diminta: {qty}.', 'error')
        return redirect(url_for('products.stok'))

    try:
        record_movement(conn, pid, 'out', -qty, note or None, None, user_id)
        conn.commit()
        flash('Stok keluar berhasil dicatat.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Gagal mencatat stok keluar: {e}', 'error')
    return redirect(url_for('products.stok'))


@products.route('/stok/sesuaikan', methods=['POST'])
@login_required
@role_required('admin')
def stok_sesuaikan():
    conn = get_db()
    pid = _parse_int(request.form.get('product_id'))
    stok_baru = _parse_int(request.form.get('stok_baru'))
    note = (request.form.get('note') or '').strip()

    user_id = session.get('user_id')

    if pid is None:
        flash('Produk tidak valid.', 'error')
        return redirect(url_for('products.stok'))
    if stok_baru is None or stok_baru < 0:
        flash('Stok baru harus angka >= 0.', 'error')
        return redirect(url_for('products.stok'))

    product = conn.execute("SELECT id FROM products WHERE id = ?", (pid,)).fetchone()
    if not product:
        flash('Produk tidak ditemukan.', 'error')
        return redirect(url_for('products.stok'))

    current = current_stock(conn, pid)
    selisih = stok_baru - current
    if selisih == 0:
        flash('Stok sudah sesuai, tidak ada perubahan.', 'info')
        return redirect(url_for('products.stok'))

    try:
        record_movement(conn, pid, 'adjust', selisih, note or None, None, user_id)
        conn.commit()
        flash('Penyesuaian stok berhasil dicatat.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Gagal menyesuaikan stok: {e}', 'error')
    return redirect(url_for('products.stok'))
