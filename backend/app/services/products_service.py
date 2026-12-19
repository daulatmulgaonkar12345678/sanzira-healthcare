"""Product persistence, automatic SEO stamping, slug history and audit logging."""
from __future__ import annotations

from typing import Any, Optional

from bson import ObjectId
from fastapi import HTTPException, status

from ..config import settings
from ..db import audit_logs, categories, products, slug_redirects, utcnow
from ..schemas import ProductCreate, ProductUpdate
from ..seo import generate_seo, public_robots, slugify, unique_slug
from . import media


# --------------------------------------------------------------------------- #
# Audit
# --------------------------------------------------------------------------- #
def audit(admin_email: str, action: str, entity: str, entity_id: Any, summary: str = "", meta: dict | None = None) -> None:
    audit_logs().insert_one(
        {
            "admin_email": admin_email,
            "action": action,
            "entity": entity,
            "entity_id": str(entity_id),
            "summary": summary,
            "meta": meta or {},
            "created_at": utcnow(),
        }
    )


# --------------------------------------------------------------------------- #
# Serialisation
# --------------------------------------------------------------------------- #
def _category_names() -> dict[str, str]:
    return {str(c["_id"]): c["name"] for c in categories().find({}, {"name": 1})}


def serialize(doc: dict[str, Any], names: Optional[dict[str, str]] = None) -> dict[str, Any]:
    names = names if names is not None else _category_names()
    cat_id = doc.get("category_id")
    cat_id_str = str(cat_id) if cat_id else None
    images = [i for i in (doc.get("images") or []) if i]
    return {
        "id": str(doc["_id"]),
        "name": doc.get("name", ""),
        "slug": doc.get("slug", ""),
        "sku": doc.get("sku", ""),
        "brand": doc.get("brand", ""),
        "manufacturer": doc.get("manufacturer", ""),
        "category_id": cat_id_str,
        "category_name": names.get(cat_id_str) if cat_id_str else None,
        "product_type": doc.get("product_type", ""),
        "composition": doc.get("composition", ""),
        "strength": doc.get("strength", ""),
        "formulation": doc.get("formulation", ""),
        "short_description": doc.get("short_description", ""),
        "description": doc.get("description", ""),
        "images": images,
        "pack_size": doc.get("pack_size", ""),
        "price": doc.get("price"),
        "show_price": bool(doc.get("show_price")),
        "currency": doc.get("currency", "INR"),
        "custom_fields": [
            {"label": cf.get("label", ""), "value": cf.get("value", "")}
            for cf in (doc.get("custom_fields") or [])
            if cf.get("label") and cf.get("value")
        ],
        "seo": doc.get("seo") or {},
        "publication_status": doc.get("publication_status", "DRAFT"),
        "is_featured": bool(doc.get("is_featured")),
        "prescription_required": bool(doc.get("prescription_required")),
        "schedule_class": doc.get("schedule_class", "NONE"),
        "compliance_status": doc.get("compliance_status", "PENDING"),
        "created_at": doc.get("created_at"),
        "updated_at": doc.get("updated_at"),
        "published_at": doc.get("published_at"),
        "deleted_at": doc.get("deleted_at"),
    }


def get_or_404(product_id: str, include_deleted: bool = True) -> dict[str, Any]:
    if not ObjectId.is_valid(product_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found.")
    doc = products().find_one({"_id": ObjectId(product_id)})
    if not doc or (doc.get("deleted_at") and not include_deleted):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found.")
    return doc


# --------------------------------------------------------------------------- #
# SEO stamping
# --------------------------------------------------------------------------- #
def stamp_seo(doc: dict[str, Any], *, force: bool = False) -> dict[str, Any]:
    """Recompute the stored seo object from the document's own verified data."""
    existing = doc.get("seo") or {}
    manual_title = doc.get("seo_title_override") or ""
    manual_desc = doc.get("seo_description_override") or ""
    if not force:
        manual_title = manual_title if manual_title else ""
        manual_desc = manual_desc if manual_desc else ""
    seo = generate_seo(
        doc,
        base_url=settings.site_url,
        slug=doc.get("slug"),
        robots=public_robots(doc),
        force_title=manual_title,
        force_description=manual_desc,
    )
    seo["generated_at"] = utcnow()
    seo["manual_override"] = bool(manual_title or manual_desc)
    if force:
        seo["manual_override"] = False
    # keep canonical fresh even if a manual description was supplied
    seo["canonical_url"] = f"{settings.site_url.rstrip('/')}/products/{doc.get('slug')}"
    if existing.get("canonical_url") and existing["canonical_url"].split("/products/")[-1] != doc.get("slug"):
        seo["slug_changed"] = True
    return seo


# --------------------------------------------------------------------------- #
# Create / update
# --------------------------------------------------------------------------- #
def _doc_from_payload(payload: ProductCreate) -> dict[str, Any]:
    data = payload.model_dump()
    data["category_id"] = ObjectId(payload.category_id) if payload.category_id else None
    data["custom_fields"] = [cf.model_dump() for cf in payload.custom_fields]
    data["seo_title_override"] = (payload.seo_title or "").strip()
    data["seo_description_override"] = (payload.seo_description or "").strip()
    data.pop("seo_title", None)
    data.pop("seo_description", None)
    data["images"] = list(payload.images)
    return data


def ensure_category(category_id: Optional[str]) -> None:
    if not category_id:
        return
    if not categories().find_one({"_id": ObjectId(category_id)}):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Category does not exist.")


def create_product(payload: ProductCreate, admin_email: str) -> dict[str, Any]:
    ensure_category(payload.category_id)
    data = _doc_from_payload(payload)
    now = utcnow()
    data["slug"] = unique_slug(products(), payload.slug or payload.name)
    data["created_at"] = now
    data["updated_at"] = now
    data["published_at"] = now if payload.publication_status == "PUBLISHED" else None
    data["deleted_at"] = None
    data["deleted_reason"] = None
    data["created_by"] = admin_email
    data["updated_by"] = admin_email
    data["seo"] = stamp_seo(data)
    data["seo"]["canonical_url"] = f"{settings.site_url.rstrip('/')}/products/{data['slug']}"

    if products().find_one({"sku": data["sku"]}):
        raise HTTPException(status.HTTP_409_CONFLICT, f"SKU {data['sku']} already exists.")
    try:
        result = products().insert_one(data)
    except Exception as exc:  # duplicate key from a racing insert
        if "duplicate key" in str(exc).lower():
            raise HTTPException(status.HTTP_409_CONFLICT, "Product name or SKU already exists.")
        raise
    data["_id"] = result.inserted_id
    audit(admin_email, "product.create", "product", result.inserted_id, f"Created {data['name']}")
    return serialize(data)


def update_product(product_id: str, payload: ProductUpdate, admin_email: str) -> dict[str, Any]:
    doc = get_or_404(product_id)
    changes = payload.model_dump(exclude_unset=True)
    regenerate = bool(changes.pop("regenerate_seo", False))
    slug_requested = changes.pop("slug", None)
    title_override = changes.pop("seo_title", "__keep__")
    desc_override = changes.pop("seo_description", "__keep__")

    if "category_id" in changes:
        ensure_category(changes["category_id"])
        changes["category_id"] = ObjectId(changes["category_id"]) if changes["category_id"] else None
    if "custom_fields" in changes and changes["custom_fields"] is not None:
        changes["custom_fields"] = [
            cf if isinstance(cf, dict) else cf.model_dump() for cf in changes["custom_fields"]
        ]
    if changes.get("sku") and changes["sku"] != doc.get("sku"):
        if products().find_one({"sku": changes["sku"], "_id": {"$ne": doc["_id"]}}):
            raise HTTPException(status.HTTP_409_CONFLICT, f"SKU {changes['sku']} already exists.")
        changes["sku"] = changes["sku"].upper()

    # slug: change only when genuinely requested
    slug_changed_from = None
    if slug_requested and slugify(slug_requested) != doc.get("slug"):
        new_slug = unique_slug(products(), slug_requested, exclude_id=doc["_id"])
        if new_slug != doc.get("slug"):
            slug_changed_from = doc.get("slug")
            changes["slug"] = new_slug
            slug_redirects().update_one(
                {"old_slug": slug_changed_from},
                {"$set": {"old_slug": slug_changed_from, "new_slug": new_slug, "created_at": utcnow()}},
                upsert=True,
            )

    if title_override != "__keep__":
        changes["seo_title_override"] = (title_override or "").strip()
    if desc_override != "__keep__":
        changes["seo_description_override"] = (desc_override or "").strip()

    was_published = doc.get("publication_status") == "PUBLISHED"
    merged = {**doc, **changes}
    if changes.get("publication_status") == "PUBLISHED" and not was_published:
        merged["published_at"] = utcnow()
    if changes.get("publication_status") and changes["publication_status"] != "PUBLISHED":
        merged["published_at"] = doc.get("published_at")
    merged["updated_at"] = utcnow()
    merged["updated_by"] = admin_email

    # compliance gate on publication
    if merged.get("publication_status") == "PUBLISHED" and settings.require_compliance_approval:
        regulated = merged.get("prescription_required") or merged.get("schedule_class") in {"H", "H1", "X"}
        if regulated and merged.get("compliance_status") != "APPROVED":
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                "Prescription / Schedule H, H1 or X products need compliance approval before publishing.",
            )

    changes["seo"] = stamp_seo(merged, force=regenerate or True)
    changes["seo"]["canonical_url"] = f"{settings.site_url.rstrip('/')}/products/{merged.get('slug')}"

    products().update_one({"_id": doc["_id"]}, {"$set": changes})
    fresh = products().find_one({"_id": doc["_id"]})

    summary = f"Updated {fresh['name']}"
    audit(
        admin_email,
        "product.update",
        "product",
        doc["_id"],
        summary,
        {"fields": sorted(changes.keys()), "slug_changed_from": slug_changed_from},
    )
    if slug_changed_from:
        audit(admin_email, "product.slug_change", "product", doc["_id"], f"{slug_changed_from} → {fresh['slug']}")
    return serialize(fresh)


# --------------------------------------------------------------------------- #
# Lifecycle
# --------------------------------------------------------------------------- #
def set_status(product_id: str, new_status: str, admin_email: str) -> dict[str, Any]:
    doc = get_or_404(product_id)
    if new_status == "PUBLISHED" and settings.require_compliance_approval:
        regulated = doc.get("prescription_required") or doc.get("schedule_class") in {"H", "H1", "X"}
        if regulated and doc.get("compliance_status") != "APPROVED":
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                "This product needs compliance approval before it can be published.",
            )
        if not (doc.get("short_description") or doc.get("description")):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Add a description before publishing.")
    update: dict[str, Any] = {"publication_status": new_status, "updated_at": utcnow(), "updated_by": admin_email}
    if new_status == "PUBLISHED" and not doc.get("published_at"):
        update["published_at"] = utcnow()
    doc.update(update)
    update["seo"] = stamp_seo(doc)
    update["seo"]["canonical_url"] = f"{settings.site_url.rstrip('/')}/products/{doc['slug']}"
    products().update_one({"_id": doc["_id"]}, {"$set": update})
    audit(admin_email, f"product.{new_status.lower()}", "product", doc["_id"], f"{doc['name']} → {new_status}")
    return serialize(products().find_one({"_id": doc["_id"]}))


def archive_product(product_id: str, admin_email: str) -> dict[str, Any]:
    return set_status(product_id, "ARCHIVED", admin_email)


def restore_product(product_id: str, admin_email: str) -> dict[str, Any]:
    """Restore an archived / soft-deleted product back to DRAFT."""
    doc = get_or_404(product_id)
    updates = {
        "deleted_at": None,
        "deleted_reason": None,
        "publication_status": "DRAFT",
        "updated_at": utcnow(),
        "updated_by": admin_email,
    }
    doc.update(updates)
    updates["seo"] = stamp_seo(doc)
    products().update_one({"_id": doc["_id"]}, {"$set": updates})
    audit(admin_email, "product.restore", "product", doc["_id"], f"Restored {doc['name']}")
    return serialize(products().find_one({"_id": doc["_id"]}))


def delete_product(product_id: str, admin_email: str, permanent: bool = False) -> dict[str, Any]:
    """Soft delete by default so old URLs can answer 410 instead of 404 forever."""
    doc = get_or_404(product_id)
    if permanent:
        products().delete_one({"_id": doc["_id"]})
        # A permanent delete must leave nothing behind that points at a page which
        # can never answer again: no redirect into a 404, no orphaned image files.
        slug_redirects().delete_many({"$or": [{"old_slug": doc["slug"]}, {"new_slug": doc["slug"]}]})
        for image in doc.get("images") or []:
            media.release_image(image)
        audit(admin_email, "product.delete_permanent", "product", doc["_id"], f"Deleted {doc['name']}")
        return {"id": str(doc["_id"]), "deleted": True, "permanent": True}
    updates = {
        "deleted_at": utcnow(),
        "deleted_reason": "archived by administrator",
        "publication_status": "ARCHIVED",
        "updated_at": utcnow(),
        "updated_by": admin_email,
    }
    doc.update(updates)
    updates["seo"] = stamp_seo(doc)
    products().update_one({"_id": doc["_id"]}, {"$set": updates})
    audit(admin_email, "product.archive", "product", doc["_id"], f"Archived {doc['name']}")
    return {"id": str(doc["_id"]), "deleted": True, "permanent": False}


# --------------------------------------------------------------------------- #
# Public read helpers
# --------------------------------------------------------------------------- #
def public_query(
    q: str | None = None,
    category_id: str | None = None,
    featured: bool | None = None,
    page: int = 1,
    page_size: int = 12,
    sort: str = "recent",
) -> dict[str, Any]:
    query: dict[str, Any] = {"publication_status": "PUBLISHED", "deleted_at": None}
    if category_id:
        if not ObjectId.is_valid(category_id):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid category filter.")
        query["category_id"] = ObjectId(category_id)
    if featured is not None:
        query["is_featured"] = featured
    if q:
        term = q.strip()[:80]
        if term:
            rx = {"$regex": _escape(term), "$options": "i"}
            query["$or"] = [
                {"name": rx},
                {"sku": rx},
                {"brand": rx},
                {"manufacturer": rx},
                {"composition": rx},
                {"short_description": rx},
                {"description": rx},
            ]
    page = max(1, min(page, 500))
    page_size = max(1, min(page_size, 48))
    total = products().count_documents(query)
    sort_spec: list[tuple[str, int]] = {
        "recent": [("published_at", -1), ("created_at", -1)],
        "name": [("name", 1)],
        "featured": [("is_featured", -1), ("published_at", -1)],
    }.get(sort, [("published_at", -1)])
    cursor = products().find(query).sort(sort_spec).skip((page - 1) * page_size).limit(page_size)
    names = _category_names()
    items = [serialize(d, names) for d in cursor]
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": max(1, -(-total // page_size)),
    }


def _escape(term: str) -> str:
    import re

    return re.escape(term)


def get_public_product(slug: str) -> dict[str, Any]:
    doc = products().find_one({"slug": slug})
    if not doc:
        redirect = slug_redirects().find_one({"old_slug": slug})
        if redirect:
            return {"__redirect__": redirect["new_slug"]}
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found.")
    if doc.get("deleted_at"):
        raise HTTPException(status.HTTP_410_GONE, "This product is no longer available.")
    if doc.get("publication_status") != "PUBLISHED":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found.")
    return serialize(doc)


def related_products(doc: dict[str, Any], limit: int = 3) -> list[dict[str, Any]]:
    query: dict[str, Any] = {
        "publication_status": "PUBLISHED",
        "deleted_at": None,
        "_id": {"$ne": doc["_id"]},
    }
    if doc.get("category_id"):
        query["category_id"] = doc["category_id"]
    items = [serialize(d) for d in products().find(query).limit(limit)]
    if len(items) < limit:
        extra = products().find(
            {
                "publication_status": "PUBLISHED",
                "deleted_at": None,
                "_id": {"$ne": doc["_id"], "$nin": [ObjectId(i["id"]) for i in items]},
            }
        ).limit(limit - len(items))
        items += [serialize(d) for d in extra]
    return items


def sitemap_entries() -> list[dict[str, Any]]:
    cursor = products().find(
        {"publication_status": "PUBLISHED", "deleted_at": None},
        {"slug": 1, "updated_at": 1, "published_at": 1, "images": 1, "name": 1},
    )
    return [
        {
            "slug": d["slug"],
            "lastmod": (d.get("updated_at") or d.get("published_at") or utcnow()).isoformat(),
            "name": d.get("name", ""),
            "image": (d.get("images") or [None])[0],
        }
        for d in cursor
    ]
