"""Test configuration: real MongoDB (separate test database), real app."""
from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Environment must be set before the app package is imported.
os.environ.setdefault("MONGO_URI", "mongodb://127.0.0.1:27017")
os.environ["MONGO_DB"] = f"sanzira_test_{uuid.uuid4().hex[:6]}"
os.environ["JWT_SECRET"] = "test-secret-" + uuid.uuid4().hex
os.environ["SITE_URL"] = "https://sanzira.example"
os.environ["COOKIE_SECURE"] = "false"
os.environ["APP_ENV"] = "test"
os.environ["REQUIRE_COMPLIANCE_APPROVAL"] = "true"
os.environ["ENQUIRY_RATE_LIMIT"] = "3"
os.environ["LOGIN_RATE_LIMIT"] = "5"
os.environ["ADMIN_EMAIL"] = "admin@sanzirahealthcare.in"
os.environ["ADMIN_PASSWORD"] = "TestAdmin!2026"

from fastapi.testclient import TestClient  # noqa: E402

from app.db import (  # noqa: E402
    admin_users,
    audit_logs,
    categories,
    enquiries,
    get_client,
    products,
    slug_redirects,
    website_settings,
)
from app.main import app  # noqa: E402
from app.security import hash_password, reset_rate_limits  # noqa: E402

ADMIN_EMAIL = os.environ["ADMIN_EMAIL"]
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]


def pytest_sessionstart(session):
    try:
        get_client().admin.command("ping")
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(f"MongoDB is required for tests: {exc}")


@pytest.fixture(scope="session", autouse=True)
def _admin_account():
    admin_users().delete_many({})
    admin_users().insert_one(
        {
            "email": ADMIN_EMAIL,
            "name": "Administrator",
            "password_hash": hash_password(ADMIN_PASSWORD),
            "is_active": True,
            "role": "admin",
            "token_version": 1,
            "created_at": None,
        }
    )
    yield


@pytest.fixture(autouse=True)
def clean_db():
    for collection in (products, categories, enquiries, audit_logs, slug_redirects, website_settings):
        collection().delete_many({})
    reset_rate_limits()
    yield


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def admin(client):
    resp = client.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert resp.status_code == 200, resp.text
    return client


def make_category(client, name="Analgesics") -> str:
    resp = client.post("/api/admin/categories", json={"name": name})
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def product_payload(**overrides):
    payload = {
        "name": "Sanzira Paracetamol 500",
        "sku": "SZ-001",
        "brand": "Sanzira",
        "manufacturer": "Verified Manufacturer",
        "composition": "Paracetamol 500 mg",
        "strength": "500 mg",
        "formulation": "Tablet",
        "pack_size": "10 x 10 Tablets",
        "short_description": "Paracetamol tablets for the Sanzira range.",
        "description": "Full verified product description for the catalogue.",
        "publication_status": "PUBLISHED",
        "is_featured": False,
        "compliance_status": "APPROVED",
        "custom_fields": [{"label": "Shelf Life", "value": "24 Months"}],
    }
    payload.update(overrides)
    return payload


PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000d49444154789c6360000002000100ffff03000006000557bfabd4000000"
    "0049454e44ae426082"
)
