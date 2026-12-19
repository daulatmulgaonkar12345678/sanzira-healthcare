"""Product CRUD, images, custom fields and lifecycle."""
from __future__ import annotations

import pytest

from .conftest import PNG_1PX, make_category, product_payload


# 5. Admin can create a product
def test_create_product_generates_slug_and_seo(admin):
    resp = admin.post("/api/admin/products", json=product_payload())
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["slug"] == "sanzira-paracetamol-500"
    assert data["seo"]["title"]
    assert data["seo"]["canonical_url"].endswith("/products/sanzira-paracetamol-500")
    assert data["seo"]["robots"] == "index,follow"
    assert data["publication_status"] == "PUBLISHED"


def test_create_requires_authentication(client):
    assert client.post("/api/admin/products", json=product_payload()).status_code == 401


def test_validation_rejects_bad_payload(admin):
    bad = admin.post("/api/admin/products", json=product_payload(sku="bad sku!"))
    assert bad.status_code == 422
    assert "fields" in bad.json()

    too_short = admin.post("/api/admin/products", json=product_payload(name="A"))
    assert too_short.status_code == 422


def test_duplicate_sku_rejected(admin):
    assert admin.post("/api/admin/products", json=product_payload()).status_code == 201
    dupe = admin.post("/api/admin/products", json=product_payload(name="Other name"))
    assert dupe.status_code == 409


# 13. Slugs are unique
def test_slug_uniqueness(admin):
    a = admin.post("/api/admin/products", json=product_payload()).json()
    b = admin.post("/api/admin/products", json=product_payload(name="Sanzira Paracetamol 500", sku="SZ-002"))
    assert b.status_code == 201
    assert b.json()["slug"] == "sanzira-paracetamol-500-2"
    assert a["slug"] != b.json()["slug"]


def test_slug_change_creates_permanent_redirect(admin):
    created = admin.post("/api/admin/products", json=product_payload()).json()
    old_slug = created["slug"]
    upd = admin.patch(f"/api/admin/products/{created['id']}", json={"slug": "new-brand-name"})
    assert upd.status_code == 200, upd.text
    assert upd.json()["slug"] == "new-brand-name"
    redirect = admin.get(f"/api/products/slug/{old_slug}")
    assert redirect.status_code == 308
    assert redirect.json()["redirect_to"] == "/products/new-brand-name"


def test_slug_is_preserved_on_normal_update(admin):
    created = admin.post("/api/admin/products", json=product_payload()).json()
    upd = admin.patch(f"/api/admin/products/{created['id']}", json={"strength": "650 mg"})
    assert upd.json()["slug"] == created["slug"]


# 6. Admin can edit a product
def test_update_product(admin):
    created = admin.post("/api/admin/products", json=product_payload()).json()
    resp = admin.patch(f"/api/admin/products/{created['id']}", json={
        "name": "Sanzira Paracetamol 650",
        "strength": "650 mg",
        "pack_size": "10 x 15 Tablets",
        "publication_status": "DRAFT",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "Sanzira Paracetamol 650"
    assert data["publication_status"] == "DRAFT"
    # SEO regenerated from the new data
    assert "Sanzira Paracetamol 650" in data["seo"]["title"]


def test_partial_update_keeps_other_fields(admin):
    created = admin.post("/api/admin/products", json=product_payload()).json()
    admin.patch(f"/api/admin/products/{created['id']}", json={"is_featured": True})
    fetched = admin.get(f"/api/admin/products/{created['id']}").json()
    assert fetched["is_featured"] is True
    assert fetched["composition"] == "Paracetamol 500 mg"


# 7. Admin can delete / archive
def test_delete_is_soft_and_public_returns_410(admin):
    created = admin.post("/api/admin/products", json=product_payload()).json()
    resp = admin.delete(f"/api/admin/products/{created['id']}")
    assert resp.status_code == 200 and resp.json()["deleted"] is True
    gone = admin.get(f"/api/products/slug/{created['slug']}")
    assert gone.status_code == 410


def test_archive_then_restore(admin):
    created = admin.post("/api/admin/products", json=product_payload()).json()
    archived = admin.post(f"/api/admin/products/{created['id']}/status/ARCHIVED")
    assert archived.status_code == 200
    assert admin.get(f"/api/products/slug/{created['slug']}").status_code == 404
    restored = admin.post(f"/api/admin/products/{created['id']}/restore")
    assert restored.status_code == 200
    assert restored.json()["publication_status"] == "DRAFT"


def test_permanent_delete(admin):
    created = admin.post("/api/admin/products", json=product_payload()).json()
    assert admin.delete(f"/api/admin/products/{created['id']}?permanent=true").status_code == 200
    assert admin.get(f"/api/admin/products/{created['id']}").status_code == 404


def test_permanent_delete_removes_redirects_and_images(admin):
    """A deleted product must not leave a redirect into a 404 or an orphaned image."""
    upload = admin.post("/api/admin/uploads", files={"file": ("pill.png", PNG_1PX, "image/png")})
    assert upload.status_code == 200, upload.text
    url = upload.json()["url"]

    created = admin.post("/api/admin/products", json={**product_payload(), "images": [url]}).json()
    renamed = admin.patch(f"/api/admin/products/{created['id']}", json={"slug": f"{created['slug']}-renamed"})
    assert renamed.status_code == 200, renamed.text

    assert admin.delete(f"/api/admin/products/{created['id']}?permanent=true").status_code == 200

    # The old slug no longer resolves to a redirect that points at a deleted page.
    assert admin.get(f"/api/products/slug/{created['slug']}").status_code == 404
    assert admin.get(f"/api/products/slug/{created['slug']}-renamed").status_code == 404
    # The uploaded file is gone too.
    assert admin.get(url).status_code == 404


# 8. Image upload
def test_image_upload(admin):
    resp = admin.post("/api/admin/uploads", files={"file": ("pill.png", PNG_1PX, "image/png")})
    assert resp.status_code == 200, resp.text
    url = resp.json()["url"]
    assert url.startswith("/media/products/")
    # uploaded file is served
    assert admin.get(url).status_code == 200


def test_image_upload_rejects_non_image(admin):
    resp = admin.post("/api/admin/uploads", files={"file": ("evil.png", b"<script>alert(1)</script>", "image/png")})
    assert resp.status_code == 415


def test_uploaded_image_used_for_og(admin):
    url = admin.post("/api/admin/uploads", files={"file": ("pill.png", PNG_1PX, "image/png")}).json()["url"]
    created = admin.post("/api/admin/products", json=product_payload(images=[url])).json()
    assert created["images"] == [url]
    assert created["seo"]["og_image"] == f"https://sanzira.example{url}"


# 9. Custom fields
def test_add_custom_fields(admin):
    created = admin.post("/api/admin/products", json=product_payload(custom_fields=[
        {"label": "Shelf Life", "value": "24 Months"},
        {"label": "Storage", "value": "Store Below 25°C"},
        {"label": "Packaging", "value": "10 x 10 Tablets"},
    ])).json()
    assert len(created["custom_fields"]) == 3


def test_custom_field_requires_label_and_value(admin):
    resp = admin.post("/api/admin/products", json=product_payload(
        custom_fields=[{"label": "Shelf Life", "value": ""}]))
    assert resp.status_code == 422


def test_custom_field_labels_cannot_repeat(admin):
    resp = admin.post("/api/admin/products", json=product_payload(custom_fields=[
        {"label": "Shelf Life", "value": "24 Months"},
        {"label": "shelf life", "value": "36 Months"},
    ]))
    assert resp.status_code == 422


# 10 / 11. Custom fields appear and disappear on the public page
def test_custom_fields_appear_and_disappear_publicly(admin):
    created = admin.post("/api/admin/products", json=product_payload(custom_fields=[
        {"label": "Shelf Life", "value": "24 Months"},
        {"label": "Flavour", "value": "Orange"},
    ])).json()
    public = admin.get(f"/api/products/slug/{created['slug']}").json()
    labels = {f["label"]: f["value"] for f in public["custom_fields"]}
    assert labels == {"Shelf Life": "24 Months", "Flavour": "Orange"}

    admin.patch(f"/api/admin/products/{created['id']}", json={
        "custom_fields": [{"label": "Shelf Life", "value": "24 Months"}]})
    public = admin.get(f"/api/products/slug/{created['slug']}").json()
    assert [f["label"] for f in public["custom_fields"]] == ["Shelf Life"]

    admin.patch(f"/api/admin/products/{created['id']}", json={"custom_fields": []})
    public = admin.get(f"/api/products/slug/{created['slug']}").json()
    assert public["custom_fields"] == []


def test_custom_fields_flow_into_structured_data(admin):
    created = admin.post("/api/admin/products", json=product_payload(custom_fields=[
        {"label": "Volume", "value": "100 ml"}])).json()
    public = admin.get(f"/api/products/slug/{created['slug']}").json()
    props = public["jsonld"]["additionalProperty"]
    assert any(p["name"] == "Volume" and p["value"] == "100 ml" for p in props)
    # enquiry-only site: no fake offers
    assert "offers" not in public["jsonld"]


def test_featured_toggle_and_duplicate(admin):
    created = admin.post("/api/admin/products", json=product_payload(is_featured=True)).json()
    assert admin.get("/api/products/featured").json()[0]["id"] == created["id"]
    dup = admin.post(f"/api/admin/products/{created['id']}/duplicate")
    assert dup.status_code == 201
    assert dup.json()["publication_status"] == "DRAFT"
    assert dup.json()["slug"] != created["slug"]


def test_regenerate_seo(admin):
    created = admin.post("/api/admin/products", json=product_payload(seo_title="Custom title kept")).json()
    assert created["seo"]["title"] == "Custom title kept"
    resp = admin.post(f"/api/admin/products/{created['id']}/regenerate-seo")
    assert resp.status_code == 200
    assert "Sanzira Healthcare" in resp.json()["seo"]["title"]


def test_compliance_gate_blocks_regulated_publication(admin):
    payload = product_payload(
        sku="SZ-RX-1", publication_status="PUBLISHED", compliance_status="PENDING",
        prescription_required=True, schedule_class="H")
    resp = admin.post("/api/admin/products", json=payload)
    assert resp.status_code == 422
    payload["compliance_status"] = "APPROVED"
    assert admin.post("/api/admin/products", json=payload).status_code == 201


def test_category_deletion_blocked_while_in_use(admin):
    cat_id = make_category(admin)
    admin.post("/api/admin/products", json=product_payload(category_id=cat_id))
    resp = admin.delete(f"/api/admin/categories/{cat_id}")
    assert resp.status_code == 409


def test_category_list_is_json_serialisable(admin):
    """Regression: the list used to return raw Mongo documents, so the ObjectId
    broke JSON encoding and the dashboard's Categories screen got a 500."""
    make_category(admin)
    resp = admin.get("/api/admin/categories")
    assert resp.status_code == 200
    rows = resp.json()
    assert rows and all(isinstance(row["id"], str) and "name" in row for row in rows)


def test_category_delete_missing_returns_404(admin):
    assert admin.delete("/api/admin/categories/000000000000000000000000").status_code == 404


def test_audit_log_records_changes(admin):
    created = admin.post("/api/admin/products", json=product_payload()).json()
    admin.patch(f"/api/admin/products/{created['id']}", json={"brand": "Updated Brand"})
    logs = admin.get("/api/admin/audit-logs").json()
    actions = [log["action"] for log in logs]
    assert "product.create" in actions
    assert "product.update" in actions
