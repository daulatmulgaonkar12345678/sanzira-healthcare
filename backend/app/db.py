"""MongoDB access, indexes and collections."""
from __future__ import annotations

import threading
from datetime import datetime, timezone
from typing import Any

from pymongo import ASCENDING, DESCENDING, MongoClient, TEXT
from pymongo.database import Database

from .config import settings

_lock = threading.Lock()
_client: MongoClient | None = None
_db: Database | None = None


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def get_client() -> MongoClient:
    global _client
    with _lock:
        if _client is None:
            _client = MongoClient(settings.mongo_uri, tz_aware=True, serverSelectionTimeoutMS=8000)
        return _client


def get_db() -> Database:
    global _db
    if _db is None:
        _db = get_client()[settings.mongo_db]
    return _db


def col(name: str):
    return get_db()[name]


# collection shortcuts -------------------------------------------------------
def admin_users():
    return col("admin_users")


def products():
    return col("products")


def categories():
    return col("categories")


def enquiries():
    return col("enquiries")


def website_settings():
    return col("website_settings")


def audit_logs():
    return col("audit_logs")


def slug_redirects():
    return col("slug_redirects")


def ensure_indexes() -> None:
    """Idempotent index creation, run at start-up and by the seed script."""
    products().create_index([("slug", ASCENDING)], unique=True)
    products().create_index([("sku", ASCENDING)], unique=True, name="sku_unique")
    products().create_index([("publication_status", ASCENDING), ("is_featured", DESCENDING)])
    products().create_index([("category_id", ASCENDING)])
    products().create_index([("updated_at", DESCENDING)])
    products().create_index(
        [("name", TEXT), ("sku", TEXT), ("brand", TEXT), ("manufacturer", TEXT), ("description", TEXT)],
        name="product_search",
    )

    categories().create_index([("slug", ASCENDING)], unique=True)
    categories().create_index([("name", ASCENDING)], unique=True)

    enquiries().create_index([("status", ASCENDING), ("created_at", DESCENDING)])
    enquiries().create_index([("created_at", DESCENDING)])
    enquiries().create_index([("reference_number", ASCENDING)], unique=True)
    enquiries().create_index([("product_id", ASCENDING)])
    enquiries().create_index([("email", ASCENDING)])
    enquiries().create_index([("phone", ASCENDING)])

    admin_users().create_index([("email", ASCENDING)], unique=True)
    slug_redirects().create_index([("old_slug", ASCENDING)], unique=True)
    audit_logs().create_index([("created_at", DESCENDING)])
    website_settings().create_index([("key", ASCENDING)], unique=True)


def mongo_error_types() -> tuple[type[BaseException], ...]:
    try:
        from pymongo.errors import DuplicateKeyError, PyMongoError

        return (DuplicateKeyError, PyMongoError)
    except Exception:  # pragma: no cover
        return (Exception,)


def health() -> dict[str, Any]:
    try:
        get_client().admin.command("ping")
        return {"database": "ok", "name": settings.mongo_db}
    except Exception as exc:  # pragma: no cover
        return {"database": "error", "detail": str(exc)}
