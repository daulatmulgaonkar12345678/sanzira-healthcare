"""SEO: metadata, canonicals, robots, sitemap, structured data and search."""
from __future__ import annotations

from app.seo import slugify
from .conftest import product_payload


# 12. Unique SEO metadata per product
def test_unique_metadata_per_product(admin):
    a = admin.post("/api/admin/products", json=product_payload()).json()
    b = admin.post("/api/admin/products", json=product_payload(name="Sanzira Cetirizine 10", sku="SZ-002",
                                                              composition="Cetirizine 10 mg",
                                                              strength="10 mg")).json()
    assert a["seo"]["title"] != b["seo"]["title"]
    assert a["seo"]["description"] != b["seo"]["description"]
    assert a["seo"]["canonical_url"] != b["seo"]["canonical_url"]
    assert len(a["seo"]["title"]) <= 70
    assert len(a["seo"]["description"]) <= 158


def test_metadata_uses_exact_product_name(admin):
    created = admin.post("/api/admin/products", json=product_payload(
        name="SANZIRA PRODUCT ABC", sku="ABC-1", composition="", strength="")).json()
    assert created["seo"]["title"].startswith("SANZIRA PRODUCT ABC")
    assert created["seo"]["description"].startswith("SANZIRA PRODUCT ABC")
    assert created["slug"] == "sanzira-product-abc"
    assert created["seo"]["og_title"] == created["seo"]["title"]
    assert created["seo"]["og_description"] == created["seo"]["description"]


def test_no_medical_claims_in_generated_copy():
    """Generated text is built from fields only; no treatment/approval language."""
    from app.seo import generate_seo

    seo = generate_seo(
        {"name": "X", "slug": "x", "short_description": "Tablets.", "publication_status": "PUBLISHED"},
        base_url="https://example.test",
    )
    banned = ["cure", "treats", "clinically proven", "who-gmp", "approved by", "best", "guaranteed"]
    text = f"{seo['title']} {seo['description']}".lower()
    for word in banned:
        assert word not in text, f"generated copy contains '{word}'"


# 20. Unpublished products are not indexed or listed
def test_draft_product_is_not_public(admin):
    created = admin.post("/api/admin/products", json=product_payload(publication_status="DRAFT")).json()
    assert admin.get(f"/api/products/slug/{created['slug']}").status_code == 404
    assert admin.get("/api/products").json()["total"] == 0
    assert admin.get("/api/sitemap").json()["products"] == []
    assert created["seo"]["robots"] == "noindex,nofollow"


def test_unpublishing_removes_from_sitemap_and_search(admin):
    created = admin.post("/api/admin/products", json=product_payload()).json()
    assert admin.get("/api/sitemap").json()["products"][0]["slug"] == created["slug"]
    admin.post(f"/api/admin/products/{created['id']}/status/DRAFT")
    assert admin.get("/api/sitemap").json()["products"] == []
    assert admin.get("/api/products", params={"q": "Paracetamol"}).json()["total"] == 0
    assert admin.get(f"/api/products/slug/{created['slug']}").status_code == 404


# 14. Sitemap updates on publish
def test_sitemap_updates_on_publish(admin):
    created = admin.post("/api/admin/products", json=product_payload(publication_status="DRAFT")).json()
    assert admin.get("/api/sitemap").json()["products"] == []
    admin.post(f"/api/admin/products/{created['id']}/status/PUBLISHED")
    entries = admin.get("/api/sitemap").json()["products"]
    assert [e["slug"] for e in entries] == [created["slug"]]


# 15. Sitemap lastmod refreshes on update
def test_sitemap_lastmod_updates(admin):
    created = admin.post("/api/admin/products", json=product_payload()).json()
    first = admin.get("/api/sitemap").json()["products"][0]["lastmod"]
    admin.patch(f"/api/admin/products/{created['id']}", json={"strength": "650 mg"})
    second = admin.get("/api/sitemap").json()["products"][0]["lastmod"]
    assert second >= first
    assert admin.get("/api/sitemap").json()["products"][0]["slug"] == created["slug"]


# 21. Canonical + robots.txt + crawlability
def test_canonical_is_self_referencing(admin):
    created = admin.post("/api/admin/products", json=product_payload()).json()
    assert created["seo"]["canonical_url"] == f"https://sanzira.example/products/{created['slug']}"


def test_robots_txt_allows_products_blocks_admin(client):
    body = client.get("/api/robots.txt").text
    assert "Disallow: /admin" in body
    assert "Sitemap: https://sanzira.example/sitemap.xml" in body
    assert "Allow: /" in body


def test_structured_data_organization_and_website(client):
    org = client.get("/api/structured-data/organization").json()
    assert org["@type"] == "Organization"
    assert org["identifier"] == "27ABSCS5154K1ZM"
    assert org["address"]["postalCode"] == "411046"
    site = client.get("/api/structured-data/website").json()
    assert site["@type"] == "WebSite"


def test_product_structured_data_has_no_fake_commerce(admin):
    created = admin.post("/api/admin/products", json=product_payload(price=125.0, show_price=True)).json()
    data = admin.get(f"/api/products/slug/{created['slug']}").json()["jsonld"]
    assert data["@type"] == "Product"
    assert data["sku"] == "SZ-001"
    for forbidden in ("offers", "aggregateRating", "review"):
        assert forbidden not in data
    assert "availability" not in str(data).lower()


# Search behaviour
def test_search_by_name_sku_and_brand(admin):
    admin.post("/api/admin/products", json=product_payload())
    admin.post("/api/admin/products", json=product_payload(
        name="Sanzira Azithral 250", sku="AZI-250", brand="Azithral", composition="Azithromycin 250 mg"))
    assert admin.get("/api/products", params={"q": "azithral"}).json()["total"] == 1
    assert admin.get("/api/products", params={"q": "AZI-250"}).json()["total"] == 1
    assert admin.get("/api/products", params={"q": "Paracetamol"}).json()["total"] >= 1
    assert admin.get("/api/products", params={"q": "nothing-matches"}).json()["total"] == 0


def test_category_filter_and_pagination(admin):
    cat = admin.post("/api/admin/categories", json={"name": "Antibiotics"}).json()["id"]
    for i in range(3):
        admin.post("/api/admin/products", json=product_payload(
            name=f"Sanzira Antibiotic {i}", sku=f"AB-{i}", category_id=cat))
    admin.post("/api/admin/products", json=product_payload(name="Sanzira Other", sku="OT-1"))
    assert admin.get("/api/products", params={"category": cat}).json()["total"] == 3
    page = admin.get("/api/products", params={"page_size": 2}).json()
    assert page["pages"] == 2 and len(page["items"]) == 2


def test_slugify_handles_trademarked_names():
    assert slugify("SANZIRA PRODUCT ABC") == "sanzira-product-abc"
    assert slugify("Sanzira Plus (500 mg)") == "sanzira-plus-500-mg"
    assert slugify("  ") == "product"
    assert len(slugify("x" * 200)) <= 70


def test_seo_overview_reports_real_issues(admin):
    created = admin.post("/api/admin/products", json=product_payload()).json()
    admin.post(f"/api/admin/products/{created['id']}/status/DRAFT")
    published = admin.post("/api/admin/products", json=product_payload(sku="SZ-9", name="Sanzira Test 9")).json()
    report = admin.get("/api/admin/seo").json()
    assert report["site_url"] == "https://sanzira.example"
    assert report["published_products"] == 1
    assert report["sitemap_url"].endswith("/sitemap.xml")
    # the published product has no image -> real issue is reported
    assert any("image" in issue["issue"].lower() for issue in report["issues"])
