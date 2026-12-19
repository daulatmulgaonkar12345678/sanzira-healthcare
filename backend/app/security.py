"""Password hashing, JWT sessions, request guards and in-process rate limiting."""
from __future__ import annotations

import hmac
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
def same_origin_guard(request: Request, origin: str | None = Header(default=None)) -> None:
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    if not origin:
        return  # server-to-server or same-origin without header
    allowed = set(settings.cors_origins) | {settings.site_url}
    if origin.rstrip("/") not in {a.rstrip("/") for a in allowed}:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Cross-origin request blocked.")


def hosting_signature(admin: dict[str, Any]) -> str:  # pragma: no cover - helper
    return hmac.new(settings.jwt_secret.encode(), admin["email"].encode(), "sha256").hexdigest()[:12]
