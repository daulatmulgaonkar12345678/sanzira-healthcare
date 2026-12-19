"""Media directory resolution and startup resilience on Vercel-style hosts.

Regression: on Vercel the bundle is read-only and MEDIA_ROOT was /var/task/media,
so `mkdir` raised OSError(E30) at import time and every /api route returned
FUNCTION_INVOCATION_FAILED — including /api/health and /api/auth/login.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parent.parent


# --------------------------------------------------------------------------- #
# Serverless detection and media root resolution
# --------------------------------------------------------------------------- #
def test_serverless_detected_from_vercel_flag(monkeypatch):
    from app import config

    monkeypatch.setenv("VERCEL", "1")
    assert config._is_serverless() is True
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.setenv("AWS_LAMBDA_FUNCTION_NAME", "sanzira")
    assert config._is_serverless() is True


def test_local_development_is_not_serverless(monkeypatch):
    from app import config

    for name in ("VERCEL", "VERCEL_ENV", "VERCEL_URL", "AWS_LAMBDA_FUNCTION_NAME"):
        monkeypatch.delenv(name, raising=False)
    assert config._is_serverless() is False


def test_serverless_media_root_defaults_to_writable_temp(monkeypatch):
    from app.config import Settings

    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.delenv("MEDIA_ROOT", raising=False)
    root = Settings().media_root
    assert root == (Path(tempfile.gettempdir()).resolve() / "media")
    # The deployment bundle is read-only, so nothing may point inside it.
    with pytest.raises(ValueError):
        root.relative_to(BACKEND)


def test_explicit_var_task_media_root_is_relocated_on_serverless(monkeypatch):
    """The exact production value that crashed must never be used there."""
    from app.config import Settings

    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("MEDIA_ROOT", "/var/task/media")
    root = Settings().media_root
    assert root == (Path(tempfile.gettempdir()).resolve() / "media")
    assert "var/task" not in root.as_posix()


def test_explicit_writable_media_root_is_respected_on_serverless(monkeypatch):
    from app.config import Settings

    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("MEDIA_ROOT", str(Path(tempfile.gettempdir()) / "custom-media"))
    root = Settings().media_root
    assert root == (Path(tempfile.gettempdir()).resolve() / "custom-media")


def test_local_default_media_root_is_unchanged(monkeypatch):
    from app.config import BASE_DIR, Settings

    for name in ("VERCEL", "VERCEL_ENV", "VERCEL_URL", "AWS_LAMBDA_FUNCTION_NAME"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("MEDIA_ROOT", raising=False)
    assert Settings().media_root == (BASE_DIR / "media").resolve()


def test_local_explicit_media_root_is_honoured(monkeypatch):
    from app.config import Settings

    for name in ("VERCEL", "VERCEL_ENV", "VERCEL_URL", "AWS_LAMBDA_FUNCTION_NAME"):
        monkeypatch.delenv(name, raising=False)
    target = Path(tempfile.gettempdir()) / "sanzira-explicit"
    monkeypatch.setenv("MEDIA_ROOT", str(target))
    assert Settings().media_root == target.resolve()


# --------------------------------------------------------------------------- #
# Startup must survive an unwritable media directory
# --------------------------------------------------------------------------- #
def test_ensure_media_dir_reports_failure_instead_of_raising(tmp_path):
    from app.main import _ensure_media_dir

    blocker = tmp_path / "not-a-directory"
    blocker.write_text("occupied", encoding="utf-8")
    assert _ensure_media_dir(blocker / "media") is False  # would raise OSError


def test_ensure_media_dir_creates_missing_folder(tmp_path):
    from app.main import _ensure_media_dir

    target = tmp_path / "nested" / "media"
    assert _ensure_media_dir(target) is True
    assert target.is_dir()


def test_media_mount_refuses_project_folder_without_crashing():
    from app.main import _media_is_safe, setup_media

    class FakeApp:
        def __init__(self):
            self.mounted = []

        def mount(self, path, *args, **kwargs):
            self.mounted.append(path)

    from app.config import BASE_DIR, settings

    original = settings.media_root
    try:
        settings.media_root = BASE_DIR
        fake = FakeApp()
        assert setup_media(fake) is False
        assert fake.mounted == []
    finally:
        settings.media_root = original


def test_application_imports_under_vercel_environment():
    """The exact production condition: VERCEL=1 and the old /var/task/media value."""
    script = (
        "import tempfile, sys\n"
        "from pathlib import Path\n"
        "from app.main import app, MEDIA_MOUNTED\n"
        "from app.config import settings\n"
        "from fastapi.testclient import TestClient\n"
        "assert MEDIA_MOUNTED is True, 'media mount failed'\n"
        "assert settings.media_root == Path(tempfile.gettempdir()).resolve() / 'media', settings.media_root\n"
        "assert settings.media_root.is_dir(), 'media dir was not created'\n"
        "with TestClient(app) as c:\n"
        "    r = c.get('/api/health')\n"
        "    assert r.status_code == 200, r.text\n"
        "    login = c.post('/api/auth/login', json={'email': 'nobody@example.com', 'password': 'wrong-password-x'})\n"
        "    assert login.status_code in {401, 429}, login.status_code\n"
        "print('OK')\n"
    )
    env = {
        **os.environ,
        "VERCEL": "1",
        "VERCEL_ENV": "production",
        "APP_ENV": "production",
        "MEDIA_ROOT": "/var/task/media",
        "CLOUDINARY_URL": "",
    }
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=str(BACKEND),
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert result.returncode == 0, f"stdout={result.stdout}\nstderr={result.stderr}"
    assert "OK" in result.stdout


# --------------------------------------------------------------------------- #
# Uploads must not silently fall back to ephemeral local disk in production
# --------------------------------------------------------------------------- #
def _upload(client):
    from .conftest import PNG_1PX

    return client.post("/api/admin/uploads", files={"file": ("pill.png", PNG_1PX, "image/png")})


def test_production_upload_without_cloudinary_returns_configuration_error(admin, monkeypatch):
    from app.config import settings

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setattr(settings, "cloudinary_url", "")
    monkeypatch.setattr(settings, "allow_local_media_in_production", False)

    folder = settings.media_root / "products"
    before = set(folder.glob("pill-*")) if folder.is_dir() else set()
    resp = _upload(admin)
    assert resp.status_code == 503, resp.text
    assert "CLOUDINARY_URL" in resp.json()["detail"]
    # Nothing may have been written to the ephemeral filesystem.
    after = set(folder.glob("pill-*")) if folder.is_dir() else set()
    assert after == before


def test_production_upload_is_allowed_when_local_disk_is_explicitly_trusted(admin, monkeypatch):
    from app.config import settings

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setattr(settings, "cloudinary_url", "")
    monkeypatch.setattr(settings, "allow_local_media_in_production", True)

    resp = _upload(admin)
    assert resp.status_code == 200, resp.text
    assert resp.json()["url"].startswith("/media/products/")


def test_production_upload_uses_cloudinary_when_configured(admin, monkeypatch):
    import httpx

    from app.config import settings

    seen = {}

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "secure_url": "https://res.cloudinary.com/demo/image/upload/sanzira/products/pill.png",
                "width": 1,
                "height": 1,
                "bytes": 68,
            }

    def fake_post(url, **kwargs):
        seen["url"] = url
        return FakeResponse()

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setattr(settings, "cloudinary_url", "cloudinary://key:secret@demo-cloud")
    monkeypatch.setattr(settings, "allow_local_media_in_production", False)
    monkeypatch.setattr(httpx, "post", fake_post)

    resp = _upload(admin)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["url"].startswith("https://res.cloudinary.com/")
    assert "demo-cloud" in seen["url"]
    assert body["bytes"] == "68"


def test_local_development_upload_still_uses_disk(admin, monkeypatch):
    from app.config import settings

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setattr(settings, "cloudinary_url", "")
    monkeypatch.setattr(settings, "serverless", False)

    resp = _upload(admin)
    assert resp.status_code == 200, resp.text
    url = resp.json()["url"]
    assert url.startswith("/media/products/")
