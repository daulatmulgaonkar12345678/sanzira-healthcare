"""Application configuration. All secrets come from environment variables."""
from __future__ import annotations

import os
import re
import tempfile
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


def _is_serverless() -> bool:
    """True on Vercel/Lambda, where the deployment bundle is a read-only filesystem.

    Writing under the bundle raises OSError(E30) and used to abort application
    import, so uploads have to live in the platform's writable temporary folder.
    """
    if os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
        return True
    return any(os.getenv(name) for name in ("VERCEL", "VERCEL_ENV", "VERCEL_URL"))


def _writable_temp_dir() -> Path:
    """The one directory a serverless function may write to (/tmp on Vercel)."""
    return Path(tempfile.gettempdir()).resolve()


def _default_media_root() -> Path:
    if _is_serverless():
        return _writable_temp_dir() / "media"
    return (BASE_DIR / "media").resolve()


def _vercel_origin() -> str:
    """The deployment's own public origin, when running on Vercel.

    SITE_URL is the authoritative value, but a deployment that forgets it used
    to fall back to http://localhost:3000. That made every canonical URL and
    sitemap entry point at localhost AND made the same-origin guard reject the
    real site's own admin login. Vercel always exposes the hostname here.
    """
    for name in ("VERCEL_PROJECT_PRODUCTION_URL", "VERCEL_URL"):
        value = _env(name)
        if not value:
            continue
        if "://" in value:
            return value.rstrip("/")
        return f"https://{value.strip('/')}"
    return ""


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
        self.site_url: str = (
            _env("SITE_URL") or _vercel_origin() or "http://localhost:3000"
        ).rstrip("/")
        # Origins allowed to send mutating requests. The site's own origin is
        # always included so a correct SITE_URL can never lock the admin out.
        if self.is_production:
            default_origins = ""
        else:
            default_origins = "http://localhost:3000,http://127.0.0.1:3000"
        origins = [o.strip() for o in os.getenv("CORS_ORIGINS", default_origins).split(",") if o.strip()]
        if self.site_url not in origins:
            origins.append(self.site_url)
        self.cors_origins: list[str] = origins
        # Admin bootstrap: used by the seed script only, never by the API at runtime.
        self.admin_email: str = os.getenv("ADMIN_EMAIL", "")
        self.admin_password: str = os.getenv("ADMIN_PASSWORD", "")
        # Image storage: Cloudinary when configured, otherwise local disk.
        self.serverless: bool = _is_serverless()
        default_media_root = _default_media_root()
        candidate_root = Path(_env("MEDIA_ROOT", str(default_media_root))).expanduser().resolve()
        # A relative or "dot" value would silently become the working directory
        # and publish app source and .env over HTTP, so it falls back to the
        # dedicated folder instead.
        unsafe_roots = {Path(candidate_root.anchor).resolve(), Path.cwd().resolve(), BASE_DIR.resolve()}
        media_root = default_media_root if candidate_root in unsafe_roots else candidate_root
        if self.serverless:
            # The bundle is read-only: a MEDIA_ROOT such as /var/task/media can
            # never be created there, so it resolves to the writable /tmp folder.
            try:
                media_root.relative_to(_writable_temp_dir())
            except ValueError:
                media_root = _default_media_root()
        self.media_root: Path = media_root
        # Serverless and production filesystems are not durable, so uploads must
        # go to Cloudinary rather than silently vanishing on the next deploy.
        self.allow_local_media_in_production: bool = _bool("ALLOW_LOCAL_MEDIA_IN_PRODUCTION", False)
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

    @property
    def media_requires_cloudinary(self) -> bool:
        """Uploads must use Cloudinary unless local disk is explicitly trusted."""
        if self.allow_local_media_in_production:
            return False
        return self.is_production or self.serverless


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
