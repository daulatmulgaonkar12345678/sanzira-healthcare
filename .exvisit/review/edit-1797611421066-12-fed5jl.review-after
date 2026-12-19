"""Public, unauthenticated read APIs plus enquiry intake."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse, PlainTextResponse

from ..config import settings
from ..db import categories, products, utcnow
from ..schemas import EnquiryIn, EnquirySubmitted
from ..security import rate_limit
from ..seo import organization_jsonld, product_jsonld, website_jsonld
from ..services import enquiries_service, products_service, settings_service

router = APIRouter(prefix="/api", tags=["public"])


@router.get("/site")
def site():
    return settings_service.public_settings()


@router.get("/categories")
def list_categories(active_only: bool = True):
    query = {"is_active": True} if active_only else {}
    counts = {
        row["_id"]: row["n"]
        for row in products().aggregate([
            {"$match": {"publication_status": "PUBLISHED", "deleted_at": None, "category_id": {"$ne": None}}},
            {"$group": {"_id": "$category_id", "n": {"$sum": 1}}},
        ])
    }
    out = []
    for c in categories().find(query).sort([("sort_order", 1), ("name", 1)]):
        out.append({
            "id": str(c["_id"]),
            "name": c.get("name", ""),
            "slug": c.get("slug", ""),
            "description": c.get("description", ""),
            "sort_order": c.get("sort_order", 0),
            "is_active": c.get("is_active", True),
            "product_count": counts.get(c["_id"], 0),
        })
    return out


@router.get("/products")
def list_products(
    q: Optional[str] = Query(default=None, max_length=80),
    category: Optional[str] = None,
    featured: Optional[bool] = None,
    page: int = 1,
    page_size: int = 12,
    sort: str = "recent",
):
    return products_service.public_query(
        q=q, category_id=category, featured=featured, page=page, page_size=page_size, sort=sort
    )


@router.get("/products/featured")
def featured(limit: int = 3):
    return products_service.public_query(featured=True, page=1, page_size=min(limit, 12))["items"]


@router.get("/products/slug/{slug}")
def product_by_slug(slug: str):
    result = products_service.get_public_product(slug)
    if "__redirect__" in result:
        return JSONResponse(
            status_code=status.HTTP_308_PERMANENT_REDIRECT,
            content={"redirect_to": f"/products/{result['__redirect__']}"},
        )
    doc = products().find_one({"slug": slug})
    result["jsonld"] = product_jsonld(doc, result.get("category_name"), settings.site_url)
    result["related"] = products_service.related_products(doc)
    return result


@router.post("/enquiries", response_model=EnquirySubmitted, status_code=201)
def submit_enquiry(payload: EnquiryIn, request: Request):
    if payload.website:
        # honeypot filled: pretend success, store nothing
        return EnquirySubmitted(reference_number="", message="Thank you.")
    rate_limit(request, "enquiry", settings.enquiry_rate_limit, settings.enquiry_rate_window)
    doc = enquiries_service.create_enquiry(payload)
    return EnquirySubmitted(
        reference_number=doc["reference_number"],
        message="Thank you. Our team will contact you within one working day.",
    )


@router.get("/sitemap")
def sitemap_data():
    return {
        "site": settings.site_url,
        "products": products_service.sitemap_entries(),
        "categories": [
            {"slug": c.get("slug"), "updated_at": (c.get("updated_at") or utcnow()).isoformat()}
            for c in categories().find({"is_active": True})
        ],
        "generated_at": utcnow().isoformat(),
    }


@router.get("/structured-data/organization")
def organization_structured_data():
    return organization_jsonld(settings_service.get_settings_doc(), settings.site_url)


@router.get("/structured-data/website")
def website_structured_data():
    return website_jsonld(settings.site_url, "Sanzira Healthcare")


@router.get("/health")
def health():
    from ..db import health as db_health

    return {"status": "ok", "database": db_health(), "time": utcnow().isoformat()}


@router.get("/robots.txt", response_class=PlainTextResponse)
def robots():
    base = settings.site_url.rstrip("/")
    return f"""User-agent: *
Allow: /
Disallow: /admin
Disallow: /api/

Sitemap: {base}/sitemap.xml
"""
