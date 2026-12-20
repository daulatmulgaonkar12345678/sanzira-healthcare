"""Authentication, authorization and security behaviour."""
from __future__ import annotations

from pathlib import Path

import jwt
import pytest

from .conftest import ADMIN_EMAIL, ADMIN_PASSWORD, PNG_1PX

WRONG = ADMIN_PASSWORD + "-nope"
NEW = ADMIN_PASSWORD + "-second"
ROTATE = ADMIN_PASSWORD + "-third"


# 1. Admin login
def test_admin_login_sets_httponly_cookie(client):
    resp = client.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert resp.status_code == 200
    assert resp.json()["email"] == ADMIN_EMAIL
    header = resp.headers["set-cookie"]
    assert "HttpOnly" in header
    assert "sanzira_admin" in header


def test_login_rejects_wrong_password(client):
    resp = client.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": WRONG})
    assert resp.status_code == 401
    assert "set-cookie" not in resp.headers


def test_login_rejects_unknown_email(client):
    resp = client.post("/api/auth/login", json={"email": "nobody@nowhere-mail.com", "password": ADMIN_PASSWORD})
    assert resp.status_code == 401


def test_login_rate_limited(client):
    for _ in range(5):
        client.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": WRONG})
    resp = client.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": WRONG})
    assert resp.status_code == 429
    assert "Retry-After" in resp.headers


# 2. Public access without login
def test_public_endpoints_need_no_login(client):
    for path in ["/api/products", "/api/categories", "/api/site", "/api/sitemap", "/api/health"]:
        assert client.get(path).status_code == 200, path


# 3. No public registration / customer accounts
def test_no_registration_or_customer_accounts(client):
    for path in ["/api/auth/register", "/api/register", "/api/signup", "/api/users", "/api/customer/login"]:
        assert client.post(path, json={}).status_code in (404, 405), path
    assert "register" not in client.get("/openapi.json").text.lower()


# 4 / 22. Unauthorized modification rejected
@pytest.mark.parametrize("method,path", [
    ("post", "/api/admin/products"),
    ("get", "/api/admin/products"),
    ("get", "/api/admin/enquiries"),
    ("get", "/api/admin/settings"),
    ("post", "/api/admin/categories"),
    ("get", "/api/admin/seo"),
    ("get", "/api/admin/stats"),
    ("post", "/api/admin/uploads"),
])
def test_admin_routes_require_auth(client, method, path):
    if method == "get":
        resp = client.get(path)
    elif "uploads" in path:
        resp = client.post(path, files={"file": ("a.png", PNG_1PX, "image/png")})
    else:
        resp = client.post(path, json={"name": "x"})
    assert resp.status_code == 401, f"{path} was not protected"


def test_invalid_and_forged_tokens_rejected(client):
    assert client.get("/api/admin/products", headers={"Authorization": "Bearer garbage"}).status_code == 401
    forged = jwt.encode({"sub": "0" * 24, "role": "admin", "jti": "1"}, "wrong-secret", algorithm="HS256")
    assert client.get("/api/admin/products", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


def test_logout_invalidates_cookie(admin):
    assert admin.get("/api/auth/me").status_code == 200
    admin.post("/api/auth/logout")
    assert admin.get("/api/auth/me").status_code == 401


def test_password_change_revokes_old_sessions(admin):
    old_token = admin.cookies.get("sanzira_admin")
    resp = admin.post("/api/auth/password", json={"current_password": ADMIN_PASSWORD, "new_password": NEW})
    assert resp.status_code == 200, resp.text
    stale = admin.get("/api/admin/products", headers={"Authorization": f"Bearer {old_token}"})
    assert stale.status_code == 401, "old session survived a password change"
    login = admin.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": NEW})
    assert login.status_code == 200
    back = admin.post("/api/auth/password", json={"current_password": NEW, "new_password": ADMIN_PASSWORD})
    assert back.status_code == 200


def test_weak_password_rejected(admin):
    weak = "a1" + "b"  # too short, no upper-case requirement needed beyond length
    resp = admin.post("/api/auth/password", json={"current_password": ADMIN_PASSWORD, "new_password": weak})
    assert resp.status_code == 422


def test_cross_origin_mutation_blocked(admin):
    resp = admin.post("/api/admin/categories", json={"name": "Blocked"},
                      headers={"Origin": "https://evil.example"})
    assert resp.status_code == 403


# --------------------------------------------------------------------------- #
# Regression: production admin login returned 403 "Cross-origin request
# blocked." because the same-origin guard only accepted SITE_URL/CORS_ORIGINS,
# which were left at localhost on Vercel. The site's own origin must always pass
# while a foreign origin stays blocked.
# --------------------------------------------------------------------------- #
def test_login_from_own_host_origin_is_allowed(client):
    # TestClient reports host="testserver"; the browser talking to the site
    # sends exactly that host in Origin.
    resp = client.post(
        "/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
        headers={"Origin": "http://testserver"},
    )
    assert resp.status_code == 200, resp.text


def test_login_from_public_origin_is_allowed(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "site_url", "https://sanzira-healthcare.vercel.app")
    monkeypatch.setattr(settings, "cors_origins", ["https://sanzira-healthcare.vercel.app"])
    resp = client.post(
        "/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
        headers={"Origin": "https://sanzira-healthcare.vercel.app"},
    )
    assert resp.status_code == 200, resp.text


def test_login_from_site_url_with_trailing_slash_is_allowed(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "site_url", "https://sanzira-healthcare.vercel.app".rstrip("/"))
    monkeypatch.setattr(settings, "cors_origins", ["https://sanzira-healthcare.vercel.app"])
    resp = client.post(
        "/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
        headers={"Origin": "https://sanzira-healthcare.vercel.app/"},
    )
    assert resp.status_code == 200, resp.text


def test_login_from_foreign_origin_is_blocked(client):
    resp = client.post(
        "/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
        headers={"Origin": "https://evil.example"},
    )
    assert resp.status_code == 403
    assert "Cross-origin" in resp.text


def test_origin_null_is_blocked(client):
    resp = client.post(
        "/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
        headers={"Origin": "null"},
    )
    assert resp.status_code == 403


def test_invalid_credentials_from_valid_origin_still_401(client):
    resp = client.post(
        "/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": WRONG},
        headers={"Origin": "http://testserver"},
    )
    assert resp.status_code == 401


def test_public_endpoints_unaffected_by_origin(client):
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/products", headers={"Origin": "https://evil.example"}).status_code == 200


def test_vercel_host_is_used_when_site_url_missing(monkeypatch):
    from app.config import Settings

    monkeypatch.delenv("SITE_URL", raising=False)
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_URL", "sanzira-healthcare-abc123.vercel.app")
    resolved = Settings()
    assert resolved.site_url == "https://sanzira-healthcare-abc123.vercel.app"
    assert resolved.site_url in resolved.cors_origins


def test_explicit_site_url_wins_over_vercel_host(monkeypatch):
    from app.config import Settings

    monkeypatch.setenv("SITE_URL", "https://sanzira-healthcare.vercel.app")
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_URL", "sanzira-healthcare-abc123.vercel.app")
    resolved = Settings()
    assert resolved.site_url == "https://sanzira-healthcare.vercel.app"


def test_admin_password_never_exposed(admin):
    resp = admin.get("/api/auth/me")
    assert "password" not in resp.text.lower()
    assert "hash" not in resp.text.lower()


# --------------------------------------------------------------------------- #
# Media directory must never expose application source or secrets.
# Regression: an empty MEDIA_ROOT once resolved to the backend folder, so
# /media/.env served the JWT secret and admin password to anyone.
# --------------------------------------------------------------------------- #
def test_media_root_defaults_to_dedicated_folder(monkeypatch):
    from app.config import BASE_DIR, Settings

    monkeypatch.delenv("MEDIA_ROOT", raising=False)
    resolved = Settings().media_root
    assert resolved != BASE_DIR, "MEDIA_ROOT must not be the backend folder"
    assert resolved == (BASE_DIR / "media").resolve()


@pytest.mark.parametrize("bad", ["", "   ", ".", "./"])
def test_empty_media_root_never_resolves_to_project(monkeypatch, bad):
    from app.config import BASE_DIR, Settings

    monkeypatch.setenv("MEDIA_ROOT", bad)
    resolved = Settings().media_root
    assert resolved != BASE_DIR
    assert resolved != Path.cwd().resolve()


def test_media_root_rejects_project_folder(monkeypatch):
    from app.config import BASE_DIR
    from app.main import _media_is_safe

    assert _media_is_safe(BASE_DIR / "media")
    assert not _media_is_safe(BASE_DIR)
    assert not _media_is_safe(Path.cwd().resolve())


def test_media_url_is_never_a_filesystem_path(monkeypatch):
    from app.config import Settings

    monkeypatch.setenv("MEDIA_URL", "C:/Program Files/Git/media")
    assert Settings().media_url == "/media"


def test_secrets_are_not_served_over_http(client):
    for path in ("/media/.env", "/media/app/config.py", "/media/requirements.txt"):
        assert client.get(path).status_code == 404, f"{path} must not be reachable"
