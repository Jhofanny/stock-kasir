from tests.conftest import login


def test_get_login_200(client):
    r = client.get("/login")
    assert r.status_code == 200
    assert b"KasirStok" in r.data


def test_dashboard_requires_login(client):
    r = client.get("/dashboard")
    assert r.status_code == 302
    assert "/login" in r.headers["Location"]


def test_login_wrong_credentials(client):
    # Flash Flask hanya tampil sekali di respons POST yang sama,
    # jadi pesan error harus dicek di r.data, bukan di GET berikutnya.
    r = login(client, "admin", "salah")
    assert r.status_code == 200
    assert b"KasirStok" in r.data
    assert b"salah" in r.data.lower()


def test_login_admin_success(client):
    r = login(client, "admin", "admin123")
    assert r.status_code == 302
    assert "/dashboard" in r.headers["Location"]
    r2 = client.get("/dashboard")
    assert r2.status_code == 200


def test_login_kasir_forbidden_laporan(client):
    r = login(client, "kasir", "kasir123")
    assert r.status_code == 302
    r2 = client.get("/dashboard")
    assert r2.status_code == 200
    r3 = client.get("/laporan/")
    assert r3.status_code == 302
