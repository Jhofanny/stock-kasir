from flask import Blueprint, render_template, request
from datetime import datetime, timedelta
from models import get_db, now_wib, WIB
from app import login_required, role_required

reports = Blueprint('reports', __name__, url_prefix='/laporan')


def _parse_tanggal(s):
    try:
        return datetime.strptime(s, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return None


@reports.route('/')
@login_required
@role_required('admin')
def ringkasan():
    today = datetime.now(WIB).date()
    q = request.args.get('tanggal')
    tgl = _parse_tanggal(q) if q else today
    if tgl is None:
        tgl = today
    tgl_str = tgl.strftime('%Y-%m-%d')

    db = get_db()
    cur = db.cursor()
    cur.execute(
        "SELECT COUNT(*), COALESCE(SUM(total),0) FROM sales WHERE date(created_at)=?",
        (tgl_str,)
    )
    row = cur.fetchone()
    jumlah_transaksi = row[0] or 0
    total_penjualan = int(row[1] or 0)

    cur.execute(
        """SELECT COALESCE(SUM(si.qty),0) FROM sale_items si
           JOIN sales s ON s.id = si.sale_id
           WHERE date(s.created_at)=?""",
        (tgl_str,)
    )
    total_item = int(cur.fetchone()[0] or 0)

    cur.execute(
        """SELECT COALESCE(SUM((si.price - p.buy_price) * si.qty),0)
           FROM sale_items si
           JOIN sales s ON s.id = si.sale_id
           JOIN products p ON p.id = si.product_id
           WHERE date(s.created_at)=?""",
        (tgl_str,)
    )
    laba_kotor = int(cur.fetchone()[0] or 0)

    cur.execute(
        """SELECT p.id, p.name, SUM(si.qty) AS qty
           FROM sale_items si
           JOIN sales s ON s.id = si.sale_id
           JOIN products p ON p.id = si.product_id
           WHERE date(s.created_at)=?
           GROUP BY p.id, p.name
           ORDER BY qty DESC
           LIMIT 5""",
        (tgl_str,)
    )
    top_produk = [
        {'id': r[0], 'name': r[1], 'qty': int(r[2] or 0)}
        for r in cur.fetchall()
    ]

    return render_template(
        'reports.html',
        mode='ringkasan',
        tanggal=tgl_str,
        jumlah_transaksi=jumlah_transaksi,
        total_penjualan=total_penjualan,
        total_item=total_item,
        laba_kotor=laba_kotor,
        top_produk=top_produk,
    )


@reports.route('/harian')
@login_required
@role_required('admin')
def harian():
    today = datetime.now(WIB).date()
    mulai = (today - timedelta(days=29)).strftime('%Y-%m-%d')
    akhir = today.strftime('%Y-%m-%d')

    db = get_db()
    cur = db.cursor()
    cur.execute(
        """SELECT date(s.created_at) AS tgl,
                  COUNT(DISTINCT s.id) AS jml_trx,
                  COALESCE(SUM(si.price * si.qty),0) AS total_penjualan,
                  COALESCE(SUM((si.price - p.buy_price) * si.qty),0) AS laba_kotor
           FROM sales s
           JOIN sale_items si ON si.sale_id = s.id
           JOIN products p ON p.id = si.product_id
           WHERE date(s.created_at) BETWEEN ? AND ?
           GROUP BY date(s.created_at)
           ORDER BY tgl DESC""",
        (mulai, akhir)
    )
    harian_rows = [
        {
            'tanggal': r[0],
            'jumlah_transaksi': int(r[1] or 0),
            'total_penjualan': int(r[2] or 0),
            'laba_kotor': int(r[3] or 0),
        }
        for r in cur.fetchall()
    ]

    return render_template('reports.html', mode='harian', harian_rows=harian_rows)


@reports.route('/stok-menipis')
@login_required
@role_required('admin')
def stok_menipis():
    db = get_db()
    cur = db.cursor()
    cur.execute(
        """SELECT id, name, stock_cache, min_stock,
                  (min_stock - stock_cache) AS kebutuhan
           FROM products
           WHERE stock_cache <= min_stock
           ORDER BY stock_cache ASC"""
    )
    produk = [
        {
            'id': r[0],
            'name': r[1],
            'stock_cache': int(r[2] or 0),
            'min_stock': int(r[3] or 0),
            'kebutuhan': int(r[4] or 0),
        }
        for r in cur.fetchall()
    ]
    return render_template('reports.html', mode='menipis', produk=produk)
