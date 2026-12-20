"""Same-origin guard: port normalization and resistance to spoofed headers."""
from __future__ import annotations

import pytest

from app.config import settings
from app.security import _normalize_origin, _trusted_origins
from .conftest import ADMIN_EMAIL, ADMIN_PASSWORD


# --------------------------------------------------------------------------- #
# _normalize_origin: scheme-specific default ports
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "raw,expected",
    [
        # Default ports are implicit and must disappear.
        ("http://example.test", "http://example.test"),
        ("http://example.test:80", "http://example.test"),
        ("https://example.test:443", "https://example.test"),
        ("https://example.test", "https://example.test"),
        # Trailing slash, case and surrounding whitespace are not significant.
        ("https://Example.TEST:443/", "https://example.test"),
        ("  http://Example.TEST:80  ", "http://example.test"),
    ],
)
def test_default_ports_are_scheme_specific(raw, expected):
    assert _normalize_origin(raw) == expected


@pytest.mark.parametrize(
    "raw,expected",
    [
        # http:443 and https:80 are NOT defaults for their scheme, so they stay
        # distinct from the bare origin. Treating every 80/443 as default (the
        # previous bug) would make a non-default port invisible.
        ("http://example.test:443", "http://example.test:443"),
        ("https://example.test:80", "https://example.test:80"),
    ],
)
def test_swapped_scheme_ports_remain_distinct(raw, expected):
    assert _normalize_origin(raw) == expected
    assert _normalize_origin(raw) != _normalize_origin(raw.split(":")[0] + "://example.test")


@pytest.mark.parametrize(
    "raw",
    [
        "http://example.test:8080",
        "https://example.test:8443",
        "https://example.test:3000",
        "http://127.0.0.1:8000",
    ],
)
def test_non_default_ports_are_preserved(raw):
    assert _normalize_origin(raw) == raw


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("https://[::1]", "https://[::1]"),
        ("https://[::1]:443", "https://[::1]"),
        ("http://[::1]:8000", "http://[::1]:8000"),
    ],
)
def test_ipv6_literal_keeps_brackets(raw, expected):
    assert _normalize_origin(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        None,
        "null",
        "NULL",
        # Malformed or out-of-range ports.
        "https://example.test:abc",
        "https://example.test:99999",
        "https://example.test:-1",
        "https://example.test:",
        "http://example.test:80:80",
        # Unsupported schemes.
        "ftp://example.test",
        "file:///etc/passwd",
        "javascript://example.test",
        "ws://example.test",
        # No host at all.
        "https://",
        "://example.test",
    ],
)
def test_malformed_and_unsupported_origins_rejected(raw):
    assert _normalize_origin(raw) == ""


# --------------------------------------------------------------------------- #
# same_origin_guard through the real API
# --------------------------------------------------------------------------- #
def _login(client, origin: str, headers: dict[str, str] | None = None):
    all_headers = {"Origin": origin}
    all_headers.update(headers or {})
    return client.post(
        "/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
        headers=all_headers,
    )


@pytest.fixture()
def vercel_site(monkeypatch):
    """Pretend to be the production Vercel deployment."""
    monkeypatch.setattr(settings, "site_url", "https://sanzira-healthcare.vercel.app")
    monkeypatch.setattr(settings, "cors_origins", ["https://sanzira-healthcare.vercel.app"])
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("VERCEL_URL", raising=False)
    monkeypatch.delenv("VERCEL_PROJECT_PRODUCTION_URL", raising=False)
    yield


def test_legitimate_production_origin_accepted(client, vercel_site):
    assert _login(client, "https://sanzira-healthcare.vercel.app").status_code == 200


def test_production_origin_with_default_port_accepted(client, vercel_site):
    assert _login(client, "https://sanzira-healthcare.vercel.app:443").status_code == 200


def test_production_origin_wrong_port_rejected(client, vercel_site):
    assert _login(client, "https://sanzira-healthcare.vercel.app:8443").status_code == 403


def test_production_origin_wrong_scheme_rejected(client, vercel_site):
    # A downgrade to http is a different origin, not a harmless variant.
    assert _login(client, "http://sanzira-healthcare.vercel.app").status_code == 403


def test_invalid_credentials_from_trusted_origin_still_401(client, vercel_site):
    resp = client.post(
        "/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD + "-wrong"},
        headers={"Origin": "https://sanzira-healthcare.vercel.app"},
    )
    assert resp.status_code == 401


# --------------------------------------------------------------------------- #
# Spoofing: Host and X-Forwarded-Proto are caller controlled and must not grant
# access. Regression risk: the previous guard rebuilt an origin from them, so
# `Origin: https://evil.example` + `Host: evil.example` was accepted.
# --------------------------------------------------------------------------- #
def test_foreign_origin_with_matching_host_header_rejected(client, vercel_site):
    resp = _login(client, "https://evil.example", {"Host": "evil.example"})
    assert resp.status_code == 403


def test_foreign_origin_with_matching_forwarded_proto_rejected(client, vercel_site):
    resp = _login(
        client,
        "https://evil.example",
        {"Host": "evil.example", "X-Forwarded-Proto": "https", "X-Forwarded-Host": "evil.example"},
    )
    assert resp.status_code == 403


def test_spoofed_host_does_not_override_configured_origin(client, vercel_site):
    # Correct origin still works even though the Host header is junk.
    assert _login(client, "https://sanzira-healthcare.vercel.app", {"Host": "evil.example"}).status_code == 200


def test_forwarded_proto_cannot_force_http_match(client, vercel_site):
    # Asking the server to treat the request as http must not admit the http origin.
    resp = _login(
        client,
        "http://sanzira-healthcare.vercel.app",
        {"X-Forwarded-Proto": "http", "Host": "sanzira-healthcare.vercel.app"},
    )
    assert resp.status_code == 403


def test_origin_null_rejected(client, vercel_site):
    assert _login(client, "null").status_code == 403


def test_foreign_origin_on_admin_mutation_rejected(admin, vercel_site):
    resp = admin.post("/api/admin/categories", json={"name": "Blocked"}, headers={"Origin": "https://evil.example"})
    assert resp.status_code == 403


def test_trusted_origins_ignore_host_header(vercel_site):
    """The allow-list is built from configuration, not from the request headers."""
    from starlette.requests import Request

    scope = {
        "type": "http",
        "method": "POST",
        "scheme": "https",
        "path": "/api/auth/login",
        "raw_path": b"/api/auth/login",
        "query_string": b"",
        "root_path": "",
        "headers": [
            (b"host", b"evil.example"),
            (b"x-forwarded-proto", b"https"),
            (b"x-forwarded-host", b"evil.example"),
            (b"origin", b"https://evil.example"),
        ],
        # The address the server is really bound to, which a caller cannot set.
        "server": ("10.0.0.7", 8000),
        "client": ("203.0.113.9", 443),
    }
    trusted = _trusted_origins(Request(scope))
    assert "https://evil.example" not in trusted
    assert "https://sanzira-healthcare.vercel.app" in trusted
    # The internal bind address is not trusted in production.
    assert not any("10.0.0.7" in origin for origin in trusted)


def test_platform_deployment_hostname_accepted_when_site_url_missing(client, monkeypatch):
    """A Vercel preview/production host is trusted even if SITE_URL is wrong."""
    from app.security import _platform_origins

    monkeypatch.setenv("VERCEL_URL", "sanzira-healthcare-abc123.vercel.app")
    monkeypatch.setattr(settings, "site_url", "http://localhost:3000")
    monkeypatch.setattr(settings, "cors_origins", ["http://localhost:3000"])
    assert "https://sanzira-healthcare-abc123.vercel.app" in {
        _normalize_origin(o) for o in _platform_origins()
    }
    assert _login(client, "https://sanzira-healthcare-abc123.vercel.app").status_code == 200


def test_public_endpoints_ignore_origin(client, vercel_site):
    for path in ("/api/health", "/api/products", "/api/site"):
        assert client.get(path, headers={"Origin": "https://evil.example"}).status_code == 200, path
