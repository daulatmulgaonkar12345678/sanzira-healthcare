"""Safe image storage: Cloudinary when configured, otherwise local disk.

Production and serverless deployments have no durable filesystem, so uploads
require CLOUDINARY_URL there; a clear configuration error is returned instead of
writing files that would disappear on the next deploy.
"""
from __future__ import annotations

import hashlib
import re
import secrets
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from ..config import settings

ALLOWED = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/avif": ".avif",
}
MAGIC = {
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
}
SAFE_NAME = re.compile(r"[^a-z0-9\-]+")


def _sniff(head: bytes) -> str | None:
    for magic, mime in MAGIC.items():
        if head.startswith(magic):
            return mime
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    if head[4:8] == b"ftyp" and head[8:12].startswith(b"avif"):
        return "image/avif"
    return None


async def store_image(file: UploadFile, admin_email: str) -> dict[str, str]:
    max_bytes = settings.max_image_mb * 1024 * 1024
    data = await file.read(max_bytes + 1)
    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Empty file.")
    if len(data) > max_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, f"Image must be under {settings.max_image_mb} MB.")
    sniffed = _sniff(data[:16])
    if sniffed not in ALLOWED:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only JPEG, PNG, WebP or AVIF images are allowed.")

    if settings.cloudinary_url:
        return _store_cloudinary(data, sniffed)

    if settings.media_requires_cloudinary:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Image storage is not configured. Set CLOUDINARY_URL: this deployment has no durable "
            "local disk, so uploads are not stored on the server.",
        )

    digest = hashlib.sha256(data).hexdigest()[:12]
    folder = settings.media_root / "products"
    folder.mkdir(parents=True, exist_ok=True)
    base = SAFE_NAME.sub("-", Path(file.filename or "product").stem.lower()).strip("-")[:40] or "product"
    name = f"{base}-{digest}-{secrets.token_hex(3)}{ALLOWED[sniffed]}"
    path = folder / name
    path.write_bytes(data)
    return {
        "url": f"{settings.media_url.rstrip('/')}/products/{name}",
        "width": "",
        "height": "",
        "bytes": str(len(data)),
    }


def _store_cloudinary(data: bytes, mime: str) -> dict[str, str]:
    """Upload through the Cloudinary REST API; no SDK dependency required."""
    import base64

    import httpx

    from urllib.parse import urlparse

    parsed = urlparse(settings.cloudinary_url)
    api_key = parsed.username or ""
    api_secret = parsed.password or ""
    cloud = parsed.hostname or ""
    if not (api_key and api_secret and cloud):
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "CLOUDINARY_URL is malformed.")
    payload = {
        "file": f"data:{mime};base64,{base64.b64encode(data).decode()}",
        "folder": "sanzira/products",
    }
    try:
        resp = httpx.post(
            f"https://api.cloudinary.com/v1_1/{cloud}/image/upload",
            data=payload,
            auth=(api_key, api_secret),
            timeout=30,
        )
    except Exception as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Image service unavailable: {exc}")
    if resp.status_code >= 400:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Image upload failed at the image service.")
    body = resp.json()
    return {
        "url": body.get("secure_url", ""),
        "width": str(body.get("width", "")),
        "height": str(body.get("height", "")),
        "bytes": str(body.get("bytes", "")),
    }


def release_image(url: str) -> bool:
    """Delete a locally stored image no product refers to any more.

    Only files under MEDIA_ROOT/products are touched, and only when the name is a
    plain file name — a crafted URL can never reach outside that folder.
    """
    if not url or settings.cloudinary_url:
        return False
    name = url.rsplit("/", 1)[-1]
    if not name or "/" in name or "\\" in name or name in {".", ".."}:
        return False
    path = settings.media_root / "products" / name
    try:
        resolved = path.resolve()
        resolved.relative_to((settings.media_root / "products").resolve())
    except (ValueError, OSError):
        return False
    if path.is_file():
        path.unlink()
        return True
    return False
