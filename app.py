import os
from functools import wraps
from datetime import datetime, timedelta

from flask import (
    Flask, redirect, url_for, session, flash, render_template, request, g,
    send_from_directory
)

import models


def rupiah(value):
    try:
        n = int(value)
    except (TypeError, ValueError):
        n = 0
    return "Rp " + f"{n:,}".replace(",", ".")


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Silakan login dulu", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def role_required(role):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if session.get("role") != role:
                flash("Akses ditolak", "error")
                return redirect(url_for("dashboard"))
            return f(*args, **kwargs)
        return wrapper
    return decorator


def create_app(db_path=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config["SECRET_KEY"] = os.environ.get(
        "KASIRSTOK_SECRET", "dev-kasirstok-rahasia"
    )
    # Path DB absolut di dalam instance_path supaya init_db dan get_db
    # memakai file yang sama (get_db menggabungkan path relatif ke instance).
    if db_path:
        db_abspath = db_path if os.path.isabs(db_path) else os.path.join(
            app.instance_path, db_path)
    else:
        db_abspath = os.path.join(app.instance_path, "kasirstok.db")
    app.config["DATABASE"] = db_abspath

    os.makedirs(app.instance_path, exist_ok=True)

    models.init_db(app.config["DATABASE"])

    from routes_products import products
    from routes_pos import pos
    from routes_reports import reports

    app.register_blueprint(products)
    app.register_blueprint(pos)
    app.register_blueprint(reports)

    app.teardown_appcontext(models.close_db)
    app.jinja_env.filters["rupiah"] = rupiah

    @app.context_processor
    def inject_user():
        if session.get("user_id"):
            user = {
                "id": session.get("user_id"),
                "username": session.get("username"),
                "role": session.get("role"),
                "name": session.get("name"),
            }
        else:
            user = None
        return {"current_user": user}

    @app.route("/sw.js")
    def service_worker():
        # Service worker WAJIB disajikan dari root supaya cakupannya "/"
        # (kalau dari /static/, cakupannya hanya /static/).
        return send_from_directory(
            app.static_folder, "sw.js", mimetype="application/javascript"
        )

    @app.route("/")
    def index():
        return redirect(url_for("dashboard"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            conn = models.get_db()
            user = models.verify_user(conn, username, password)
            if user:
                session.clear()
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["role"] = user["role"]
                session["name"] = user["name"] or user["username"]
                flash("Login berhasil", "success")
                return redirect(url_for("dashboard"))
            flash("Username atau password salah", "error")
        return render_template("login.html")

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        conn = models.get_db()
        today = models.now_wib()[:10]

        sales_row = conn.execute(
            "SELECT COALESCE(SUM(total), 0) AS total, COUNT(*) AS jumlah "
            "FROM sales WHERE substr(created_at, 1, 10) = ?",
            (today,),
        ).fetchone()
        today_total = sales_row["total"] if sales_row else 0
        today_count = sales_row["jumlah"] if sales_row else 0

        low_stock_row = conn.execute(
            "SELECT COUNT(*) AS n FROM products "
            "WHERE stock_cache <= min_stock"
        ).fetchone()
        low_stock_count = low_stock_row["n"] if low_stock_row else 0

        week_ago = (datetime.now(models.WIB) - timedelta(days=7)).strftime("%Y-%m-%d")
        top_products = conn.execute(
            "SELECT p.id, p.name, SUM(si.qty) AS total_qty "
            "FROM sale_items si JOIN sales s ON si.sale_id = s.id "
            "JOIN products p ON si.product_id = p.id "
            "WHERE substr(s.created_at, 1, 10) >= ? "
            "GROUP BY p.id, p.name "
            "ORDER BY total_qty DESC LIMIT 5",
            (week_ago,),
        ).fetchall()

        recent_sales = conn.execute(
            "SELECT * FROM sales ORDER BY id DESC LIMIT 5"
        ).fetchall()

        return render_template(
            "dashboard.html",
            today_total=today_total,
            today_count=today_count,
            low_stock_count=low_stock_count,
            top_products=top_products,
            recent_sales=recent_sales,
        )

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="127.0.0.1", port=5000, debug=True)
