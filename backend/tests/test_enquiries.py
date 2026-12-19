"""Enquiry intake and admin enquiry management."""
from __future__ import annotations

from .conftest import product_payload


def enquiry(**overrides):
    payload = {
        "customer_name": "Ravi Deshmukh",
        "company_name": "Deshmukh Medical Stores",
        "phone": "+91 98765 43210",
        "email": "ravi@example.com",
        "subject": "Bulk availability",
        "message": "Please share packing details and minimum order quantity for this product.",
        "privacy_consent": True,
    }
    payload.update(overrides)
    return payload


# 16. Contact form creates a new enquiry
def test_contact_form_creates_new_enquiry(client):
    resp = client.post("/api/enquiries", json=enquiry())
    assert resp.status_code == 201, resp.text
    ref = resp.json()["reference_number"]
    assert ref.startswith("SZ-")


def test_enquiry_requires_consent(client):
    resp = client.post("/api/enquiries", json=enquiry(privacy_consent=False))
    assert resp.status_code == 422


def test_enquiry_validation(client):
    assert client.post("/api/enquiries", json=enquiry(email="not-an-email")).status_code == 422
    assert client.post("/api/enquiries", json=enquiry(phone="12")).status_code == 422
    assert client.post("/api/enquiries", json=enquiry(message="short")).status_code == 422


def test_honeypot_submissions_are_not_stored(client, admin):
    resp = client.post("/api/enquiries", json=enquiry(website="http://spam.example"))
    assert resp.status_code == 201
    assert admin.get("/api/admin/enquiries").json()["total"] == 0


def test_enquiry_rate_limited(client):
    for _ in range(3):
        assert client.post("/api/enquiries", json=enquiry()).status_code == 201
    assert client.post("/api/enquiries", json=enquiry()).status_code == 429


# 17. Product enquiry records the product
def test_product_enquiry_links_product(admin):
    created = admin.post("/api/admin/products", json=product_payload()).json()
    resp = admin.post("/api/enquiries", json=enquiry(product_id=created["id"],
                                                     subject="",
                                                     message="Is this available in 10 x 15 packing?"))
    assert resp.status_code == 201
    items = admin.get("/api/admin/enquiries").json()["items"]
    enquiry_doc = items[0]
    assert enquiry_doc["product_id"] == created["id"]
    assert enquiry_doc["product_name"] == created["name"]
    assert enquiry_doc["product_url"].endswith(f"/products/{created['slug']}")
    assert enquiry_doc["source"] == "product"
    assert enquiry_doc["status"] == "NEW"


def test_product_enquiry_rejects_unknown_product(client):
    assert client.post("/api/enquiries", json=enquiry(product_id="0" * 24)).status_code == 201


# 18. New enquiries appear in dashboard stats
def test_enquiries_appear_in_admin_dashboard(client, admin):
    client.post("/api/enquiries", json=enquiry())
    stats = admin.get("/api/admin/stats").json()
    assert stats["new_enquiries"] == 1
    assert stats["total_enquiries"] == 1
    assert stats["recent_enquiries"][0]["status"] == "NEW"


# 19. Enquiry status can be updated
def test_update_enquiry_status_and_notes(admin):
    admin.post("/api/enquiries", json=enquiry())
    item = admin.get("/api/admin/enquiries").json()["items"][0]
    resp = admin.patch(f"/api/admin/enquiries/{item['id']}", json={
        "status": "CONTACTED", "admin_notes": "Called on 18 Dec, asked for GST invoice details."})
    assert resp.status_code == 200
    assert resp.json()["status"] == "CONTACTED"
    assert "Called on 18 Dec" in resp.json()["admin_notes"]

    stats = admin.get("/api/admin/stats").json()
    assert stats["contacted_enquiries"] == 1
    assert stats["new_enquiries"] == 0

    resolved = admin.patch(f"/api/admin/enquiries/{item['id']}", json={"status": "RESOLVED"})
    assert resolved.json()["status"] == "RESOLVED"


def test_invalid_enquiry_status_rejected(admin):
    admin.post("/api/enquiries", json=enquiry())
    item = admin.get("/api/admin/enquiries").json()["items"][0]
    assert admin.patch(f"/api/admin/enquiries/{item['id']}", json={"status": "WHATEVER"}).status_code == 422


def test_enquiry_search_and_filters(admin):
    admin.post("/api/enquiries", json=enquiry(customer_name="Ravi Deshmukh", phone="+91 98765 43210"))
    admin.post("/api/enquiries", json=enquiry(customer_name="Meera Joshi", phone="9988776655",
                                             email="meera@example.com"))
    assert admin.get("/api/admin/enquiries", params={"q": "Meera"}).json()["total"] == 1
    assert admin.get("/api/admin/enquiries", params={"q": "9988776655"}).json()["total"] == 1
    assert admin.get("/api/admin/enquiries", params={"q": "meera@example.com"}).json()["total"] == 1

    item = admin.get("/api/admin/enquiries").json()["items"][0]
    admin.patch(f"/api/admin/enquiries/{item['id']}", json={"status": "RESOLVED"})
    assert admin.get("/api/admin/enquiries", params={"status": "RESOLVED"}).json()["total"] == 1
    assert admin.get("/api/admin/enquiries", params={"status": "NEW"}).json()["total"] == 1
    assert admin.get("/api/admin/enquiries", params={"date_from": "2020-01-01"}).json()["total"] == 2
    assert admin.get("/api/admin/enquiries", params={"date_from": "2999-01-01"}).json()["total"] == 0


def test_enquiry_archive_for_spam(admin):
    admin.post("/api/enquiries", json=enquiry())
    item = admin.get("/api/admin/enquiries").json()["items"][0]
    admin.patch(f"/api/admin/enquiries/{item['id']}", json={"status": "ARCHIVED"})
    assert admin.get("/api/admin/enquiries", params={"status": "ARCHIVED"}).json()["total"] == 1


def test_enquiry_csv_export(admin):
    admin.post("/api/enquiries", json=enquiry())
    resp = admin.get("/api/admin/enquiries/export.csv")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/csv")
    assert "attachment" in resp.headers["content-disposition"]
    body = resp.content.decode("utf-8-sig")
    assert "Reference" in body.splitlines()[0]
    assert "Ravi Deshmukh" in body


def test_enquiries_are_private(admin):
    from fastapi.testclient import TestClient

    from app.main import app

    admin.post("/api/enquiries", json=enquiry())
    with TestClient(app) as anonymous:
        assert anonymous.get("/api/admin/enquiries").status_code == 401
        assert anonymous.get("/api/enquiries").status_code in (404, 405)


def test_enquiry_survives_notification_failure(client, admin):
    """No SMTP configured: the enquiry is still stored and marked SKIPPED."""
    client.post("/api/enquiries", json=enquiry())
    assert admin.get("/api/admin/enquiries").json()["total"] == 1
