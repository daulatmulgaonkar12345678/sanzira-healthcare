"""Admin-only APIs. Every route requires the single administrator session."""
from __future__ import annotations

import csv
import io
import mimetypes
import re
import secrets
import uuid
from datetime import datetime
from typing import Any, Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from fastapi.responses import StreamingResponse

from ..config import settings
from ..db import (
    audit_logs,
    categories,
    enquiries,
    products,
    slug_redirects,
    utcnow,
)
from ..schemas import (
    CategoryIn,
    DashboardStats,
    EnquiryOut,
    EnquiryUpdate,
    EnquiryListOut,
    ProductCreate,
    ProductListOut,
    ProductOut,
    ProductUpdate,
    SiteSettingsIn,
)
from ..security import AdminDep, same_origin_guard
from ..seo import slugify, unique_slug
from ..services import enquiries_service, media, products_service, settings_service

router = APIRouter(
    prefix="/api/admin",
    tags=["admin"],
    dependencies=[Depends(same_origin_guard)],
)


# --------------------------------------------------------------------------- #
# Dashboard
# --------------------------------------------------------------------------- #
@router.get("/stats", response_model=DashboardStats)
def dashboard_stats(admin: AdminDep):
    live = {"deleted_at": None}
    es = enquiries_service.stats()
    recent_products = [
        {
            "id": str(p["_id"]),
            "name": p.get("name"),
            "sku": p.get("sku"),
            "status": p.get("publication_status"),
            "updated_at": p.get("updated_at"),
        }
        for p in products().find({}, {"name": 1, "sku": 1, "publication_status": 1, "updated_at": 1})
        .sort("updated_at", -1)
        .limit(5)
    ]
    recent_enquiries = [
        {
            "id": str(e["_id"]),
            "reference_number": e.get("reference_number"),
            "customer_name": e.get("customer_name"),
            "status": e.get("status"),
            "created_at": e.get("created_at"),
        }
        for e in enquiries().find({}).sort("created_at", -1).limit(5)
    ]
    seo_issues = seo_audit()[:6]
    return DashboardStats(
        total_products=products().count_documents({**live}),
        published_products=products().count_documents({**live, "publication_status": "PUBLISHED"}),
        draft_products=products().count_documents({**live, "publication_status": "DRAFT"}),
        archived_products=products().count_documents(
            {"$or": [{"publication_status": "ARCHIVED"}, {"deleted_at": {"$ne": None}}]}
        ),
        featured_products=products().count_documents({**live, "is_featured": True, "publication_status": "PUBLISHED"}),
        new_enquiries=es["new"],
        total_enquiries=es["total"],
        contacted_enquiries=es["contacted"],
        resolved_enquiries=es["resolved"],
        archived_enquiries=es["archived"],
        categories=categories().count_documents({}),
        recent_products=recent_products,
        recent_enquiries=recent_enquiries,
        seo_issues=seo_issues,
    )


# --------------------------------------------------------------------------- #
# Products
# --------------------------------------------------------------------------- #
@router.get("/products", response_model=ProductListOut)
def admin_list_products(
    admin: AdminDep,
    q: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    category: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
):
    query: dict[str, Any] = {}
    if status_filter and status_filter != "ALL":
        if status_filter == "ARCHIVED":
            query["$or"] = [{"publication_status": "ARCHIVED"}, {"deleted_at": {"$ne": None}}]
        else:
            query["publication_status"] = status_filter
    if category and ObjectId.is_valid(category):
        query["category_id"] = ObjectId(category)
    if q:
        rx = {"$regex": re.escape(q.strip()[:80]), "$options": "i"}
        and_clause = {"$or": [{"name": rx}, {"sku": rx}, {"brand": rx}, {"manufacturer": rx}]}
        if "$or" in query:
            query = {"$and": [{k: v} for k, v in query.items()] + [and_clause]}
        else:
            query.update(and_clause)
    page = max(1, page)
    page_size = max(1, min(page_size, 100))
    total = products().count_documents(query)
    cursor = products().find(query).sort("updated_at", -1).skip((page - 1) * page_size).limit(page_size)
    names = products_service._category_names()
    return ProductListOut(
        items=[ProductOut(**products_service.serialize(d, names)) for d in cursor],
        total=total,
        page=page,
        page_size=page_size,
        pages=max(1, -(-total // page_size)),
    )


@router.post("/products", response_model=ProductOut, status_code=201)
def create_product(payload: ProductCreate, admin: AdminDep):
    return ProductOut(**products_service.create_product(payload, admin["email"]))


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: str, admin: AdminDep):
    doc = products_service.get_or_404(product_id)
    data = products_service.serialize(doc)
    data["images"] = data["images"]
    return ProductOut(**data)


@router.patch("/products/{product_id}", response_model=ProductOut)
def update_product(product_id: str, payload: ProductUpdate, admin: AdminDep):
    return ProductOut(**products_service.update_product(product_id, payload, admin["email"]))


@router.post("/products/{product_id}/status/{new_status}", response_model=ProductOut)
def change_status(product_id: str, new_status: str, admin: AdminDep):
    new_status = new_status.upper()
    if new_status not in {"DRAFT", "PUBLISHED", "ARCHIVED"}:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unknown status.")
    return ProductOut(**products_service.set_status(product_id, new_status, admin["email"]))


@router.post("/products/{product_id}/restore", response_model=ProductOut)
def restore(product_id: str, admin: AdminDep):
    return ProductOut(**products_service.restore_product(product_id, admin["email"]))


@router.delete("/products/{product_id}")
def delete_product(product_id: str, admin: AdminDep, permanent: bool = False):
    return products_service.delete_product(product_id, admin["email"], permanent=permanent)


@router.post("/products/{product_id}/regenerate-seo", response_model=ProductOut)
def regenerate_seo(product_id: str, admin: AdminDep):
    from ..services.products_service import stamp_seo

    doc = products_service.get_or_404(product_id)
    doc["seo_title_override"] = ""
    doc["seo_description_override"] = ""
    seo = stamp_seo(doc, force=True)
    seo["canonical_url"] = f"{settings.site_url.rstrip('/')}/products/{doc['slug']}"
    products().update_one(
        {"_id": doc["_id"]},
        {"$set": {
            "seo": seo,
            "seo_title_override": "",
            "seo_description_override": "",
            "updated_at": utcnow(),
            "updated_by": admin["email"],
        }},
    )
    products_service.audit(admin["email"], "product.seo_regenerate", "product", doc["_id"], doc["name"])
    return ProductOut(**products_service.serialize(products().find_one({"_id": doc["_id"]})))


@router.post("/products/{product_id}/duplicate", response_model=ProductOut, status_code=201)
def duplicate_product(product_id: str, admin: AdminDep):
    doc = products_service.get_or_404(product_id)
    payload = {
        k: doc.get(k)
        for k in [
            "name", "sku", "brand", "manufacturer", "product_type", "composition", "strength",
            "formulation", "short_description", "description", "images", "pack_size", "price",
            "show_price", "currency", "custom_fields", "prescription_required", "schedule_class",
        ]
    }
    payload["name"] = f"{doc.get('name')} (copy)"
    payload["sku"] = f"{doc.get('sku')}-CP{secrets.token_hex(2).upper()}"
    payload["category_id"] = str(doc["category_id"]) if doc.get("category_id") else None
    payload["publication_status"] = "DRAFT"
    payload["is_featured"] = False
    payload["compliance_status"] = "PENDING"
    created = products_service.create_product(ProductCreate(**payload), admin["email"])
    return ProductOut(**created)


# --------------------------------------------------------------------------- #
# Image upload
# --------------------------------------------------------------------------- #
@router.post("/uploads")
async def upload_image(admin: AdminDep, file: UploadFile = File(...)):
    return await media.store_image(file, admin["email"])


# --------------------------------------------------------------------------- #
# Categories
# --------------------------------------------------------------------------- #
@router.get("/categories")
def admin_categories(admin: AdminDep):
    # Serialised through _category_out: raw Mongo documents carry an ObjectId,
    # which JSON encoding cannot represent (it used to answer 500).
    return [
        _category_out(c)
        for c in categories().find({}).sort([("sort_order", 1), ("name", 1)])
    ]


@router.post("/categories", status_code=201)
def create_category(payload: CategoryIn, admin: AdminDep):
    if categories().find_one({"name": payload.name}):
        raise HTTPException(status.HTTP_409_CONFLICT, "A category with this name already exists.")
    doc = payload.model_dump()
    doc["slug"] = unique_category_slug(payload.slug or payload.name)
    doc["created_at"] = utcnow()
    doc["updated_at"] = utcnow()
    result = categories().insert_one(doc)
    products_service.audit(admin["email"], "category.create", "category", result.inserted_id, payload.name)
    doc["_id"] = result.inserted_id
    return _category_out(doc)


@router.patch("/categories/{category_id}")
def update_category(category_id: str, payload: CategoryIn, admin: AdminDep):
    if not ObjectId.is_valid(category_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found.")
    doc = categories().find_one({"_id": ObjectId(category_id)})
    if not doc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found.")
    data = payload.model_dump()
    if data["name"] != doc["name"] and categories().find_one({"name": data["name"]}):
        raise HTTPException(status.HTTP_409_CONFLICT, "A category with this name already exists.")
    data["slug"] = data.get("slug") or doc["slug"]
    if slugify(data["slug"]) != doc["slug"]:
        data["slug"] = unique_category_slug(data["slug"], exclude_id=doc["_id"])
    data["updated_at"] = utcnow()
    categories().update_one({"_id": doc["_id"]}, {"$set": data})
    products_service.audit(admin["email"], "category.update", "category", doc["_id"], data["name"])
    return _category_out(categories().find_one({"_id": doc["_id"]}))


@router.delete("/categories/{category_id}")
def delete_category(category_id: str, admin: AdminDep):
    if not ObjectId.is_valid(category_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found.")
    oid = ObjectId(category_id)
    if not categories().find_one({"_id": oid}):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found.")
    in_use = products().count_documents({"category_id": oid, "deleted_at": None})
    if in_use:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"{in_use} product(s) still use this category. Reassign them first.",
        )
    categories().delete_one({"_id": oid})
    products_service.audit(admin["email"], "category.delete", "category", oid, "")
    return {"deleted": True}


def unique_category_slug(desired: str, exclude_id=None) -> str:
    base = slugify(desired)
    candidate, n = base, 1
    while True:
        query: dict[str, Any] = {"slug": candidate}
        if exclude_id is not None:
            query["_id"] = {"$ne": exclude_id}
        if not categories().find_one(query):
            return candidate
        n += 1
        candidate = f"{base}-{n}"


def _category_out(doc: dict[str, Any]) -> dict[str, Any]:
    count = products().count_documents({"category_id": doc["_id"], "publication_status": "PUBLISHED", "deleted_at": None})
    return {
        "id": str(doc["_id"]),
        "name": doc.get("name"),
        "slug": doc.get("slug"),
        "description": doc.get("description", ""),
        "sort_order": doc.get("sort_order", 0),
        "is_active": doc.get("is_active", True),
        "product_count": count,
    }


# --------------------------------------------------------------------------- #
# Enquiries
# --------------------------------------------------------------------------- #
@router.get("/enquiries", response_model=EnquiryListOut)
def list_enquiries(
    admin: AdminDep,
    q: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
):
    return EnquiryListOut(**enquiries_service.list_enquiries(
        q=q, status_filter=status_filter, date_from=date_from, date_to=date_to,
        page=page, page_size=page_size,
    ))


@router.get("/enquiries/export.csv")
def export_enquiries(admin: AdminDep, q: Optional[str] = None, status_filter: Optional[str] = Query(default=None, alias="status")):
    data = enquiries_service.export_csv(q=q, status_filter=status_filter)
    products_service.audit(admin["email"], "enquiry.export", "enquiry", "all", "CSV export")
    filename = f"sanzira-enquiries-{datetime.utcnow().strftime('%Y-%m-%d')}.csv"
    return StreamingResponse(
        io.BytesIO(data.encode("utf-8-sig")),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/enquiries/{enquiry_id}", response_model=EnquiryOut)
def get_enquiry(enquiry_id: str, admin: AdminDep):
    return EnquiryOut(**enquiries_service.get_enquiry(enquiry_id))


@router.delete("/enquiries/{enquiry_id}")
def delete_enquiry(enquiry_id: str, admin: AdminDep):
    """Remove a spam or duplicate enquiry. Enquiries carry personal data, so this
    is a real delete rather than an archive status."""
    result = enquiries_service.delete_enquiry(enquiry_id)
    products_service.audit(admin["email"], "enquiry.delete", "enquiry", enquiry_id, "deleted")
    return result


@router.patch("/enquiries/{enquiry_id}", response_model=EnquiryOut)
def update_enquiry(enquiry_id: str, payload: EnquiryUpdate, admin: AdminDep):
    result = enquiries_service.update_enquiry(enquiry_id, payload)
    products_service.audit(
        admin["email"], "enquiry.update", "enquiry", enquiry_id,
        f"{result['status']}", {"fields": list(payload.model_dump(exclude_unset=True).keys())},
    )
    return EnquiryOut(**result)


# --------------------------------------------------------------------------- #
# Settings
# --------------------------------------------------------------------------- #
@router.get("/settings")
def get_settings(admin: AdminDep):
    return settings_service.get_settings_doc()


@router.put("/settings")
def put_settings(payload: SiteSettingsIn, admin: AdminDep):
    doc = settings_service.update_settings(payload, admin["email"])
    products_service.audit(admin["email"], "settings.update", "settings", "site", "Website settings saved")
    return doc


# --------------------------------------------------------------------------- #
# SEO overview
# --------------------------------------------------------------------------- #
def seo_audit() -> list[dict[str, Any]]:
    """Real checks against stored data — no invented scores."""
    issues: list[dict[str, Any]] = []
    names = products_service._category_names()
    for p in products().find({"deleted_at": None}):
        seo = p.get("seo") or {}
        label = {"id": str(p["_id"]), "name": p.get("name"), "slug": p.get("slug")}
        if p.get("publication_status") != "PUBLISHED":
            continue
        if not seo.get("title"):
            issues.append({**label, "level": "error", "issue": "Missing SEO title"})
        elif len(seo["title"]) > 70:
            issues.append({**label, "level": "warn", "issue": "SEO title longer than 70 characters"})
        if not seo.get("description"):
            issues.append({**label, "level": "error", "issue": "Missing meta description"})
        elif not (110 <= len(seo.get("description", "")) <= 165):
            issues.append({**label, "level": "warn", "issue": "Meta description outside 110-165 characters"})
        if not seo.get("canonical_url", "").endswith(p.get("slug", "")):
            issues.append({**label, "level": "error", "issue": "Canonical URL does not match current slug"})
        if not p.get("short_description"):
            issues.append({**label, "level": "warn", "issue": "No short description (used for listings and meta)"})
        if not p.get("images"):
            issues.append({**label, "level": "warn", "issue": "No product image (Open Graph image is empty)"})
        if not p.get("category_id"):
            issues.append({**label, "level": "warn", "issue": "No category (weaker internal linking)"})
        if p.get("compliance_status") != "APPROVED" and (
            p.get("prescription_required") or p.get("schedule_class") in {"H", "H1", "X"}
        ):
            issues.append({**label, "level": "error", "issue": "Regulated product published without compliance approval"})
    return issues


@router.get("/seo")
def seo_overview(admin: AdminDep):
    published = products().count_documents({"publication_status": "PUBLISHED", "deleted_at": None})
    with_canonical = products().count_documents(
        {"publication_status": "PUBLISHED", "deleted_at": None, "seo.canonical_url": {"$exists": True, "$ne": ""}}
    )
    with_image = products().count_documents(
        {"publication_status": "PUBLISHED", "deleted_at": None, "images.0": {"$exists": True}}
    )
    with_description = products().count_documents(
        {"publication_status": "PUBLISHED", "deleted_at": None, "seo.description": {"$nin": ["", None]}}
    )
    return {
        "site_url": settings.site_url,
        "sitemap_url": f"{settings.site_url.rstrip('/')}/sitemap.xml",
        "robots_url": f"{settings.site_url.rstrip('/')}/robots.txt",
        "published_products": published,
        "with_canonical": with_canonical,
        "with_meta_description": with_description,
        "with_og_image": with_image,
        "issues": seo_audit(),
        "slug_redirects": [
            {"old_slug": r["old_slug"], "new_slug": r["new_slug"], "created_at": r.get("created_at")}
            for r in slug_redirects().find({}).sort("created_at", -1).limit(20)
        ],
        "last_audit": utcnow(),
    }


@router.get("/audit-logs")
def list_audit_logs(admin: AdminDep, limit: int = 50):
    return [
        {
            "id": str(d["_id"]),
            "action": d.get("action"),
            "entity": d.get("entity"),
            "entity_id": d.get("entity_id"),
            "summary": d.get("summary"),
            "admin": d.get("admin_email"),
            "created_at": d.get("created_at"),
        }
        for d in audit_logs().find({}).sort("created_at", -1).limit(min(limit, 200))
    ]
