"""Password hashing, JWT sessions, request guards and in-process rate limiting."""
from __future__ import annotations

import hmac
import os
import time
from datetime import timedelta
from typing import Annotated, Any

import bcrypt
import jwt
from fastapi import Cookie, Depends, Header, HTTPException, Request, status

from .config import settings
from .db import admin_users, utcnow


# --------------------------------------------------------------------------- #
# Passwords
# --------------------------------------------------------------------------- #
def hash_password(password: str) -> str:
    if len(password) < 10:
        raise ValueError("Administrator password must be at least 10 characters.")
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


# --------------------------------------------------------------------------- #
# Tokens
# --------------------------------------------------------------------------- #
def create_token(admin: dict[str, Any]) -> tuple[str, int]:
    issued = utcnow()
    expires = issued + timedelta(hours=settings.session_hours)
    payload = {
        "sub": str(admin["_id"]),
        "email": admin["email"],
        "role": "admin",
        "iat": int(issued.timestamp()),
        "exp": int(expires.timestamp()),
        "jti": str(admin.get("token_version", 1)),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, int(expires.timestamp())


def decode_token(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired. Please sign in again.")
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid session.")
    if payload.get("role") != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Administrator access required.")
    return payload


def _extract_token(request: Request) -> str | None:
    cookie = request.cookies.get(settings.cookie_name)
    if cookie:
        return cookie
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip()
    return None


def current_admin(request: Request) -> dict[str, Any]:
    """FastAPI dependency: the signed-in administrator, or 401."""
    token = _extract_token(request)
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required.")
    payload = decode_token(token)
    from bson import ObjectId

    try:
        oid = ObjectId(payload["sub"])
    except Exception:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid session.")
    admin = admin_users().find_one({"_id": oid})
    if not admin or not admin.get("is_active", True):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Administrator not found.")
    if str(payload.get("jti", "1")) != str(admin.get("token_version", 1)):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session revoked. Please sign in again.")
    return admin


AdminDep = Annotated[dict[str, Any], Depends(current_admin)]


# --------------------------------------------------------------------------- #
# Rate limiting (single-process memory bucket)
# --------------------------------------------------------------------------- #
_buckets: dict[str, list[float]] = {}


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rate_limit(request: Request, key: str, limit: int, window: int) -> None:
    ident = f"{key}:{client_ip(request)}"
    now = time.time()
    hits = [t for t in _buckets.get(ident, []) if now - t < window]
    if len(hits) >= limit:
        retry = int(window - (now - hits[0])) + 1
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"Too many requests. Please try again in {retry} seconds.",
            headers={"Retry-After": str(retry)},
        )
    hits.append(now)
    _buckets[ident] = hits


def reset_rate_limits() -> None:
    _buckets.clear()


# --------------------------------------------------------------------------- #
# CSRF: same-origin guard for mutations from browsers
# --------------------------------------------------------------------------- #
# Origin comparison is exact on (scheme, host, port), so the port a scheme
# implies by default is the one that has to be dropped from both sides.
_DEFAULT_PORTS = {"http": 80, "https": 443}


def _normalize_origin(value: str | None) -> str:
    """Reduce an origin to scheme://host[:port] for tolerant comparison.

    Browsers send just the origin in the Origin header, but proxies and some
    clients send a full URL with a trailing slash, and hosts are case
    insensitive, so https://X.example:443/ and https://x.example must compare
    equal. Only http and https are understood; anything else (a malformed port,
    a missing host, a non-web scheme, the opaque "null" origin) normalises to
    "" so the caller can reject it.
    """
    if not value:
        return ""
    from urllib.parse import urlsplit

    candidate = value.strip()
    if not candidate or candidate.lower() == "null":
        return ""
    if "://" not in candidate:
        candidate = f"https://{candidate}"
    try:
        parts = urlsplit(candidate)
        scheme = (parts.scheme or "").lower()
        # Accessing .port raises ValueError on a non-numeric or out-of-range port
        # such as https://x.example:abc or :99999, so keep the access guarded.
        port = parts.port
        host = parts.hostname
    except ValueError:
        return ""
    if scheme not in _DEFAULT_PORTS or not host:
        return ""
    # A trailing colon ("https://x.example:") is a malformed port, not a default.
    if parts.netloc.endswith(":"):
        return ""
    # IPv6 literals must keep their brackets or the rebuilt origin is ambiguous.
    host_part = f"[{host}]" if ":" in host else host
    if port is not None and port != _DEFAULT_PORTS[scheme]:
        return f"{scheme}://{host_part}:{port}"
    return f"{scheme}://{host_part}"


def _platform_origins() -> set[str]:
    """Deployment hostnames the hosting platform published for this app.

    These are set by Vercel in the function environment, never by the caller,
    so they are safe to trust when SITE_URL was left unset. That was the
    production failure this guard has to survive: SITE_URL stayed at localhost
    and the site's own admin login was rejected as cross-origin.
    """
    origins: set[str] = set()
    for name in ("VERCEL_PROJECT_PRODUCTION_URL", "VERCEL_URL", "VERCEL_BRANCH_URL"):
        value = (os.getenv(name) or "").strip()
        if not value:
            continue
        origins.add(value if "://" in value else f"https://{value}")
    return origins


def _server_origins(request: Request) -> set[str]:
    """Origins implied by the address the ASGI server itself is bound to.

    Read straight from the ASGI ``server`` scope entry (uvicorn's own binding).
    ``request.url`` must not be used here: Starlette rebuilds it from the Host
    header when one is present, which would make it caller-controlled and let
    ``Origin: https://evil.example`` plus ``Host: evil.example`` through.
    """
    server = request.scope.get("server") or (None, None)
    host, port = server[0], (server[1] if len(server) > 1 else None)
    if not host or host in {"0.0.0.0", "::"}:
        return set()
    local = host in {"127.0.0.1", "::1", "localhost"}
    if settings.is_production and not local:
        # In production the public origin is configured (SITE_URL) or published by
        # the platform, so an internal bind address never needs to be trusted.
        return set()
    # A loopback dev server has no TLS terminator in front of it, so the browser
    # may legitimately report either scheme for it.
    schemes = ("http", "https")
    host_part = f"[{host}]" if ":" in host else host
    # Normalise so a default port (http:80, https:443) is dropped exactly as it is
    # for the submitted Origin; otherwise the two sides look different.
    return {
        normalised
        for normalised in (
            _normalize_origin(f"{scheme}://{host_part}:{port}" if port else f"{scheme}://{host_part}")
            for scheme in schemes
        )
        if normalised
    }


def _trusted_origins(request: Request) -> set[str]:
    """Every origin allowed to send a mutating request, as normalised strings.

    Deliberately excludes the Host header and X-Forwarded-Proto: both are
    caller-controlled, and trusting them would let anyone satisfy the check
    with ``Origin: https://evil.example`` plus a matching ``Host`` header.
    """
    configured = set(settings.cors_origins) | {settings.site_url}
    return {
        normalised
        for normalised in (
            *(_normalize_origin(value) for value in configured if value),
            *(_normalize_origin(value) for value in _platform_origins()),
            *_server_origins(request),
        )
        if normalised
    }


def same_origin_guard(request: Request, origin: str | None = Header(default=None)) -> None:
    """Reject state-changing requests that come from a foreign site (CSRF).

    A strict allow-list: the submitted Origin must match one of the configured
    origins (SITE_URL, CORS_ORIGINS), a hostname the hosting platform assigned
    to this deployment, or the address the ASGI server is bound to. Foreign
    origins and the opaque "null" origin are refused.
    """
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    if not origin:
        return  # server-to-server or same-origin without header
    submitted = _normalize_origin(origin)
    if not submitted or submitted not in _trusted_origins(request):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Cross-origin request blocked.")


def hosting_signature(admin: dict[str, Any]) -> str:  # pragma: no cover - helper
    return hmac.new(settings.jwt_secret.encode(), admin["email"].encode(), "sha256").hexdigest()[:12]
