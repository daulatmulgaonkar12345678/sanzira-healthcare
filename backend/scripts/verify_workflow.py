"""Independent HTTP walk-through of the whole workflow against the running stack.

Deliberately not the browser harness: this drives the FastAPI surface directly
(plus the Next.js proxy) so the same behaviour is proven twice, by two different
clients. It creates its own records and deletes them at the end.

    cd backend && python -m scripts.verify_workflow
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

API = os.getenv("VERIFY_API", "http://127.0.0.1:8000").rstrip("/")
SITE = os.getenv("VERIFY_SITE", "http://localhost:3000").rstrip("/")
EMAIL = os.getenv("ADMIN_EMAIL", "")
PASSWORD = os.getenv("ADMIN_PASSWORD", "")

results: list[tuple[bool, str, str]] = []
_token = ""


class Session:
    """Cookie-carrying client, exactly what the admin dashboard uses."""

    def __init__(self) -> None:
        self.cookie = ""
        self.set_cookie_header = ""

    def call(self, method: str, path: str, body: object | None = None, *, raw: bool = False):
        data = json.dumps(body).encode() if body is not None else None
        headers = {"Accept": "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        if self.cookie:
            headers["Cookie"] = self.cookie
        req = urllib.request.Request(f"{API}{path}", data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as res:
                cookie = res.headers.get("set-cookie")
                if cookie:
                    # Keep the attributes too: HttpOnly/SameSite are part of what is verified.
                    self.set_cookie_header = cookie
                    self.cookie = cookie.split(";")[0]
                payload = res.read()
                return res.status, (payload if raw else json.loads(payload or b"null"))
        except urllib.error.HTTPError as exc:
            payload = exc.read()
            try:
                parsed = json.loads(payload or b"null")
            except json.JSONDecodeError:
                parsed = payload.decode("utf-8", "replace")
            return exc.code, parsed


def check(ok: bool, name: str, detail: str = "") -> None:
    results.append((bool(ok), name, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}{f' — {detail}' if detail else ''}")


def public(path: str) -> tuple[int, str, dict[str, str]]:
    req = urllib.request.Request(f"{SITE}{path}", headers={"Accept": "text/html"})
    try:
        with urllib.request.urlopen(req) as res:
            return res.status, res.read().decode("utf-8", "replace"), dict(res.headers)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace"), dict(exc.headers)


def main() -> int:
    global _token
    _token = uuid.uuid4().hex[:6]
    admin = Session()
    name = f"Workflow Verification Tablet {_token}"
    sku = f"WF-{_token.upper()}"
    category_name = f"Workflow Category {_token}"
    created_id = category_id = None

    # 1. sign in ------------------------------------------------------------
    status, _ = admin.call("POST", "/api/auth/login", {"email": EMAIL, "password": "wrong-password-123"})
    check(status == 401, "A wrong password is refused", f"status {status}")
    status, me = admin.call("POST", "/api/auth/login", {"email": EMAIL, "password": PASSWORD})
    check(status == 200 and me.get("email") == EMAIL, "The administrator signs in", f"status {status}")
    header = admin.set_cookie_header.lower()
    check("sanzira_admin=" in header and "httponly" in header and "samesite=lax" in header,
          "The session is an httpOnly SameSite=Lax cookie", header.split(";", 1)[0] + ("; HttpOnly; SameSite=Lax" if "httponly" in header else ""))

    # 2. category + product with custom fields ------------------------------
    status, cat = admin.call("POST", "/api/admin/categories", {"name": category_name, "is_active": True})
    category_id = cat.get("id") if isinstance(cat, dict) else None
    check(status == 201 and category_id, "A category is created", f"status {status}")

    status, product = admin.call(
        "POST",
        "/api/admin/products",
        {
            "name": name,
            "sku": sku,
            "category_id": category_id,
            "product_type": "Tablet",
            "composition": "Verification composition 10 mg",
            "strength": "10 mg",
            "pack_size": "10 x 10 tablets",
            "short_description": "Created by the HTTP workflow verification.",
            "description": "Created by the HTTP workflow verification. Safe to delete.",
            "publication_status": "DRAFT",
            "compliance_status": "APPROVED",
            "custom_fields": [
                {"label": "Shelf Life", "value": "24 Months"},
                {"label": "Storage", "value": "Below 25 C"},
                {"label": "Batch", "value": f"B-{_token}"},
            ],
        },
    )
    created_id = product.get("id") if isinstance(product, dict) else None
    check(status == 201 and created_id, "A product is created with custom fields", f"status {status}")
    check(
        [f.get("label") for f in product.get("custom_fields", [])] == ["Shelf Life", "Storage", "Batch"],
        "All three custom fields are stored",
    )
    slug = product.get("slug", "")
    check(bool(slug), "A slug is generated automatically", slug)

    # 3. image upload --------------------------------------------------------
    png = _tiny_png()
    boundary = f"----verify{uuid.uuid4().hex}"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="verify.png"\r\n'
        f"Content-Type: image/png\r\n\r\n"
    ).encode() + png + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        f"{API}/api/admin/uploads",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}", "Cookie": admin.cookie},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as res:
            upload = json.loads(res.read())
            upload_status = res.status
    except urllib.error.HTTPError as exc:
        upload, upload_status = {}, exc.code
    check(upload_status == 200 and str(upload.get("url", "")).startswith("/media/"), "An image uploads", f"status {upload_status} {upload.get('url', '')}")
    image_url = upload.get("url", "")

    status, product = admin.call("PATCH", f"/api/admin/products/{created_id}", {"images": [image_url]})
    check(status == 200 and product.get("images") == [image_url], "The image is attached to the product", str(product.get("images")))
    status, _, _ = public(image_url)
    check(status == 200, "The stored image is served at /media", f"status {status}")

    # 4. publish -------------------------------------------------------------
    status, product = admin.call("POST", f"/api/admin/products/{created_id}/status/PUBLISHED")
    check(status == 200 and product.get("publication_status") == "PUBLISHED", "The product is published", f"status {status}")
    seo = product.get("seo", {})
    check(seo.get("title", "").startswith(name), "An SEO title is generated", seo.get("title", ""))
    check(len(seo.get("description", "")) >= 40, "A meta description is generated", seo.get("description", "")[:70])
    check(seo.get("canonical_url") == f"http://localhost:3000/products/{slug}", "The canonical URL is generated", seo.get("canonical_url", ""))
    check(seo.get("robots", "").replace(" ", "") == "index,follow", "The robots directive allows indexing", seo.get("robots", ""))
    check(seo.get("og_image", "").endswith(image_url), "The Open Graph image uses the upload", seo.get("og_image", ""))

    # 5. the public page and its metadata ------------------------------------
    status, html, _ = public(f"/products/{slug}")
    check(status == 200, "The public product page returns 200", f"status {status}")
    check(name in html, "The public page shows the product name")
    check("Shelf Life" in html and "24 Months" in html, "The custom field renders publicly")
    check(f'<link rel="canonical" href="http://localhost:3000/products/{slug}"' in html, "The page carries the canonical link")
    check('name="robots" content="index, follow"' in html, "The page is indexable")
    check('application/ld+json' in html and '"Product"' in html, "The page carries Product structured data")

    status, sitemap, _ = public("/sitemap.xml")
    check(status == 200 and f"http://localhost:3000/products/{slug}<" in sitemap, "The product is in the sitemap")
    status, robots_txt, _ = public("/robots.txt")
    check(status == 200 and "Disallow: /admin" in robots_txt, "robots.txt blocks the dashboard")

    # 6. enquiries -----------------------------------------------------------
    enquiry = {
        "customer_name": f"Workflow Enquirer {_token}",
        "phone": "9876500077",
        "email": f"workflow-{_token}@example.com",
        "subject": "Workflow verification",
        "message": "Checking the enquiry workflow end to end.",
        "privacy_consent": True,
        "product_id": created_id,
    }
    status, submitted = admin.call("POST", "/api/enquiries", enquiry)
    check(status == 201 and submitted.get("reference_number"), "A public enquiry is accepted", f"status {status} {submitted.get('reference_number', '')}")

    status, inbox = admin.call("GET", "/api/admin/enquiries?status=NEW&page_size=50")
    match = next((e for e in inbox.get("items", []) if e.get("customer_name") == enquiry["customer_name"]), None)
    check(status == 200 and match is not None, "The enquiry appears in the admin inbox")
    check(match and match.get("status") == "NEW", "It arrives with status NEW", str(match.get("status") if match else None))
    check(match and match.get("product_id") == created_id, "It is linked to the product")

    if match:
        status, updated = admin.call("PATCH", f"/api/admin/enquiries/{match['id']}", {"status": "CONTACTED", "admin_notes": "Called."})
        check(status == 200 and updated.get("status") == "CONTACTED", "The enquiry status is updated", f"status {status}")

        status, anon = Session().call("PATCH", f"/api/admin/enquiries/{match['id']}", {"status": "RESOLVED"})
        check(status == 401, "An anonymous caller cannot change an enquiry", f"status {status}")

    # Rate limiting is part of the enquiry contract: a burst from one address is
    # refused rather than flooding the inbox.
    statuses = []
    for _ in range(7):
        s_code, _ = Session().call(
            "POST",
            "/api/enquiries",
            {
                "customer_name": "Rate Limit Probe",
                "phone": "9876500077",
                "email": "rate-probe@example.com",
                "subject": "Rate limit probe",
                "message": "Checking that a burst of submissions is refused.",
                "privacy_consent": True,
            },
        )
        statuses.append(s_code)
    check(429 in statuses, "A burst of enquiries is rate limited", f"statuses {statuses}")

    # 7. unpublish -----------------------------------------------------------
    status, _ = admin.call("POST", f"/api/admin/products/{created_id}/status/DRAFT")
    check(status == 200, "The product is unpublished", f"status {status}")
    status, sitemap, _ = public("/sitemap.xml")
    check(f"http://localhost:3000/products/{slug}<" not in sitemap, "It leaves the sitemap")
    status, _, _ = public(f"/products/{slug}")
    check(status == 404, "Its public page returns 404", f"status {status}")

    # 8. authorization -------------------------------------------------------
    anon = Session()
    for method, path, payload in [
        ("GET", "/api/admin/products", None),
        ("GET", "/api/admin/enquiries", None),
        ("POST", "/api/admin/products", {"name": "Anon", "sku": "ANON"}),
        ("DELETE", f"/api/admin/products/{created_id}", None),
        ("GET", "/api/admin/settings", None),
        ("PUT", "/api/admin/settings", {"company_name": "Hacked"}),
    ]:
        status, _ = anon.call(method, path, payload)
        check(status in (401, 403, 422), f"Anonymous {method} {path.replace(created_id or '', '<id>')} is refused", f"status {status}")

    for path in ["/media/.env", "/media/app/config.py", "/.env", "/backend/.env"]:
        status, _ = anon.call("GET", path, raw=True)
        check(status in (404, 403), f"{path} is not served", f"status {status}")

    # 9. cleanup -------------------------------------------------------------
    if created_id:
        status, _ = admin.call("DELETE", f"/api/admin/products/{created_id}?permanent=true")
        check(status == 200, "The verification product is deleted", f"status {status}")
    if match:
        admin.call("PATCH", f"/api/admin/enquiries/{match['id']}", {"status": "ARCHIVED"})
    if category_id:
        status, _ = admin.call("DELETE", f"/api/admin/categories/{category_id}")
        check(status == 200, "The verification category is deleted", f"status {status}")

    failed = [r for r in results if not r[0]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    return 1 if failed else 0


def _tiny_png() -> bytes:
    """A minimal valid 2x2 PNG, built here so the repo needs no binary fixture."""
    import struct
    import zlib

    width = height = 2
    raw = b"".join(b"\x00" + b"\x0e\x7a\x5f" * width for _ in range(height))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


if __name__ == "__main__":
    raise SystemExit(main())
