"""Tes PWA KasirStok: manifest, service worker, dan meta di halaman."""
import json

from conftest import login


def test_manifest_valid(client):
    r = client.get("/static/manifest.webmanifest")
    assert r.status_code == 200
    data = json.loads(r.data.decode("utf-8"))
    assert data["name"].startswith("KasirStok")
    assert data["short_name"] == "KasirStok"
    assert data["display"] == "standalone"
    assert data["start_url"] == "/kasir/"
    assert data["theme_color"] == "#17252D"
    icons = {i["sizes"]: i["src"] for i in data["icons"]}
    assert "192x192" in icons and "512x512" in icons


def test_manifest_icons_exist(client):
    for path in ("/static/icon-192.png", "/static/icon-512.png",
                 "/static/apple-touch-icon.png"):
        r = client.get(path)
        assert r.status_code == 200
        assert r.content_type.startswith("image/png")
        assert len(r.data) > 1000


def test_sw_route(client):
    r = client.get("/sw.js")
    assert r.status_code == 200
    assert "application/javascript" in r.content_type
    assert b"kasirstok-v2" in r.data
    assert b"checkout" in r.data  # aturan: transaksi tidak di-cache


def test_login_page_has_pwa_tags(client):
    r = client.get("/login")
    assert r.status_code == 200
    html = r.data.decode("utf-8")
    assert "manifest.webmanifest" in html
    assert 'name="theme-color"' in html
    assert "apple-touch-icon" in html
    assert "pwa.js" in html


def test_dashboard_page_has_pwa_tags(client):
    login(client, "admin", "admin123")
    r = client.get("/dashboard")
    assert r.status_code == 200
    html = r.data.decode("utf-8")
    assert "manifest.webmanifest" in html
    assert 'name="theme-color"' in html
    assert "pwa.js" in html
