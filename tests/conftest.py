import sqlite3
import pytest
from app import create_app
from models import create_user


@pytest.fixture
def app(tmp_path):
    db_path = tmp_path / "kasirstok.db"
    application = create_app(str(db_path))
    application.config.update(TESTING=True, SECRET_KEY="tes")
    conn = sqlite3.connect(str(db_path))
    try:
        create_user(conn, "admin", "admin123", "admin", "Admin")
        create_user(conn, "kasir", "kasir123", "kasir", "Kasir")
        conn.commit()
    finally:
        conn.close()
    return application


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, username, password):
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=False,
    )
