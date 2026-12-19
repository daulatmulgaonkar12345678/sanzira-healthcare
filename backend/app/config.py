"""Application configuration. All secrets come from environment variables."""
from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

try:  # optional: load backend/.env for local development
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env")
except Exception:  # pragma: no cover
    pass


def _env(name: str, default: str = "") -> str:
    """Read an environment variable, treating an empty value as unset.

    An empty value is common in .env templates; without this guard
    `Path("")` silently becomes the current working directory.
    """
    raw = os.getenv(name)
    if raw is None or not str(raw).strip():
        return default
    return str(raw).strip()


def _bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    """Runtime settings resolved once at import time."""

    def __init__(self) -> None:
        self.mongo_uri: str = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017")
        self.mongo_db: str = os.getenv("MONGO_DB", "sanzira")
        self.jwt_secret: str = os.getenv("JWT_SECRET", "dev-only-insecure-secret-change-me")
        self.jwt_algorithm: str = "HS256"
        self.session_hours: int = int(os.getenv("SESSION_HOURS", "12"))
        self.cookie_name: str = os.getenv("SESSION_COOKIE", "sanzira_admin")
        self.cookie_secure: bool = _bool("COOKIE_SECURE", False)
        self.site_url: str = os.getenv("SITE_URL", "http://localhost:3000").rstrip("/")
        self.cors_origins: list[str] = [
            o.strip() for o in os.getenv(
                "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
            ).split(",") if o.strip()
        ]
        # Admin bootstrap: used by the seed script only, never by the API at runtime.
        self.admin_email: str = os.getenv("ADMIN_EMAIL", "")
        self.admin_password: str = os.getenv("ADMIN_PASSWORD", "")
        # Image storage: local disk by default, Cloudinary when configured.
        default_media_root = (BASE_DIR / "media").resolve()
        candidate_root = Path(_env("MEDIA_ROOT", str(default_media_root))).expanduser().resolve()
        # A relative or "dot" value would silently become the working directory
        # and publish app source and .env over HTTP, so it falls back to the
        # dedicated folder instead.
        unsafe_roots = {Path(candidate_root.anchor).resolve(), Path.cwd().resolve(), BASE_DIR.resolve()}
        self.media_root: Path = default_media_root if candidate_root in unsafe_roots else candidate_root
        # MEDIA_URL is a URL path, never a filesystem path. Reject anything that
        # is not a clean "/segment" value (e.g. a Windows path leaked in by a shell).
        raw_media_url = _env("MEDIA_URL", "/media")
        self.media_url: str = (
            raw_media_url.rstrip("/")
            if re.fullmatch(r"/[A-Za-z0-9._\-/]*", raw_media_url)
            else "/media"
        ) or "/media"
        self.cloudinary_url: str = os.getenv("CLOUDINARY_URL", "")
        self.enquiry_rate_limit: int = int(os.getenv("ENQUIRY_RATE_LIMIT", "5"))
        self.enquiry_rate_window: int = int(os.getenv("ENQUIRY_RATE_WINDOW", "600"))
        self.login_rate_limit: int = int(os.getenv("LOGIN_RATE_LIMIT", "8"))
        self.login_rate_window: int = int(os.getenv("LOGIN_RATE_WINDOW", "300"))
        self.max_image_mb: int = int(os.getenv("MAX_IMAGE_MB", "6"))
        self.require_compliance_approval: bool = _bool("REQUIRE_COMPLIANCE_APPROVAL", True)

    @property
    def is_production(self) -> bool:
        return os.getenv("APP_ENV", "development").lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
