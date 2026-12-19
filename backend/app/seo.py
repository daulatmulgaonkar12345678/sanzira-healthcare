"""Automatic, product-derived SEO.

Everything here is generated from verified product data the administrator typed.
Nothing invents medical claims, prices, ratings, availability or certifications.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Iterable

COMPANY = "Sanzira Healthcare"
TITLE_MAX = 62
DESC_MAX = 158

_STOP_TAIL = {"and", "or", "of", "the", "for", "with", "by"}


# --------------------------------------------------------------------------- #
# Slugs
# --------------------------------------------------------------------------- #
def slugify(text: str, max_length: int = 70) -> str:
    """URL slug: ASCII, lowercase, hyphen separated, word-boundary safe."""
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.replace("&", " and ")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    text = re.sub(r"-{2,}", "-", text).strip("-")
    if not text:
        return "product"
    if len(text) <= max_length:
        return text
    cut = text[:max_length]
    if "-" in cut:
        cut = cut[: cut.rfind("-")]
    return cut.strip("-") or "product"


def unique_slug(product_col, desired: str, exclude_id=None) -> str:
    """Guarantee a unique slug, appending -2, -3 ... when needed."""
    base = slugify(desired)
    candidate = base
    n = 1
    while True:
        query: dict[str, Any] = {"slug": candidate}
        if exclude_id is not None:
            query["_id"] = {"$ne": exclude_id}
        if product_col.find_one(query, {"_id": 1}) is None:
            return candidate
        n += 1
        candidate = f"{base}-{n}"


# --------------------------------------------------------------------------- #
# Copy helpers
# --------------------------------------------------------------------------- #
def _clean(text: str | None) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _truncate(text: str, limit: int) -> str:
    text = _clean(text)
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ,;:-") + "…"


def _spec_parts(product: dict[str, Any]) -> list[str]:
    """Verified specification fragments, de-duplicated, composition first."""
    composition = _clean(product.get("composition"))
    raw = [
        composition,
        _clean(product.get("strength")),
        _clean(product.get("formulation")),
    ]
    pack = _clean(product.get("pack_size"))
    if pack:
        raw.append(f"pack {pack}")
    out: list[str] = []
    for item in raw:
        if not item:
            continue
        if any(item.lower() in existing.lower() for existing in out):
            continue
        out.append(item)
    return out


def build_meta_description(product: dict[str, Any]) -> str:
    """Name-led description from real fields only; always ends with the factual CTA."""
    name = _clean(product.get("name")) or "Product"
    tail = "View product information, specifications and submit a product enquiry."
    budget = DESC_MAX - len(tail) - 2

    core = f"{name} by {COMPANY}"
    if len(core) > budget:
        core = name
    if len(core) > budget:
        core = _truncate(name, budget).rstrip("… ").rstrip(" ,;-—")

    chosen: list[str] = []
    for spec in _spec_parts(product):
        trial = f"{core} — {', '.join(chosen + [spec])}"
        if len(trial) <= budget:
            chosen.append(spec)

    head = core + (f" — {', '.join(chosen)}" if chosen else "") + "."
    if len(head) + 1 + len(tail) > DESC_MAX:
        head = head[: DESC_MAX - len(tail) - 2].rstrip(" ,;—-, ") + "."
    return f"{head} {tail}"


def build_seo_title(product: dict[str, Any]) -> str:
    name = _clean(product.get("name")) or "Product"
    composition = _clean(product.get("composition"))
    suffix = f" | {COMPANY}"
    if len(name) + len(suffix) <= TITLE_MAX:
        candidate = f"{name}{suffix}"
        if composition and len(candidate) + len(composition) + 3 <= TITLE_MAX:
            return f"{name} ({composition}){suffix}"
        return candidate
    return _truncate(name, TITLE_MAX - len(suffix)) + suffix


def build_image_alt(product: dict[str, Any], index: int = 0) -> str:
    name = _clean(product.get("name")) or "Product"
    form = _clean(product.get("formulation"))
    pack = _clean(product.get("pack_size"))
    parts = [name]
    if form:
        parts.append(form)
    if pack and index == 0:
        parts.append(pack)
    parts.append(COMPANY)
    return " — ".join(parts[:2]) + (f" ({pack})" if pack and index == 0 else "") + f" | {COMPANY}"


def build_og_description(product: dict[str, Any]) -> str:
    return build_meta_description(product)


# --------------------------------------------------------------------------- #
# The SEO record
# --------------------------------------------------------------------------- #
def generate_seo(
    product: dict[str, Any],
    *,
    base_url: str,
    slug: str | None = None,
    robots: str | None = None,
    force_description: str | None = None,
    force_title: str | None = None,
) -> dict[str, Any]:
    """Produce the stored `seo` object for a product document."""
    slug = slug or product.get("slug") or slugify(product.get("name") or "product")
    canonical = f"{base_url.rstrip('/')}/products/{slug}"
    images: Iterable[str] = product.get("images") or []
    first_image = next(iter([i for i in images if i]), None)
    og_image = first_image
    if og_image and og_image.startswith("/"):
        og_image = f"{base_url.rstrip('/')}{og_image}"
    title = _clean(force_title) or build_seo_title(product)
    description = _clean(force_description) or build_meta_description(product)
    return {
        "title": _truncate(title, 70),
        "description": _truncate(description, DESC_MAX),
        "canonical_url": canonical,
        "robots": robots or "index,follow",
        "og_title": _truncate(title, 70),
        "og_description": _truncate(description, DESC_MAX),
        "og_image": og_image or "",
        "og_type": "website",
        "generated_at": None,  # stamped by the service layer
        "auto_generated": not bool(_clean(force_title) or _clean(force_description)),
    }


def public_robots(product: dict[str, Any]) -> str:
    """Unpublished, archived or unpublished-for-compliance products must not be indexed."""
    if product.get("publication_status") != "PUBLISHED" or product.get("deleted_at"):
        return "noindex,nofollow"
    if product.get("compliance_status") == "HOLD":
        return "noindex,nofollow"
    return "index,follow"


# --------------------------------------------------------------------------- #
# Structured data
# --------------------------------------------------------------------------- #
def product_jsonld(product: dict[str, Any], category_name: str | None, base_url: str) -> dict[str, Any]:
    """Product schema using verified fields only: no offers, ratings or inventory."""
    base = base_url.rstrip("/")
    url = f"{base}/products/{product.get('slug')}"
    images = [i if str(i).startswith("http") else f"{base}{i}" for i in (product.get("images") or []) if i]
    data: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": product.get("name"),
        "url": url,
        "description": _clean(product.get("short_description")) or _clean(product.get("description"))[:300] or None,
        "sku": product.get("sku"),
        "category": category_name or None,
        "brand": {"@type": "Brand", "name": product.get("brand")} if product.get("brand") else None,
        "manufacturer": {"@type": "Organization", "name": product.get("manufacturer")}
        if product.get("manufacturer")
        else None,
        "image": images or None,
        "additionalProperty": [
            {"@type": "PropertyValue", "name": cf.get("label"), "value": cf.get("value")}
            for cf in (product.get("custom_fields") or [])
            if cf.get("label") and cf.get("value")
        ]
        or None,
    }
    if product.get("composition"):
        data["material"] = product["composition"]
    if product.get("strength"):
        data["additionalProperty"] = (data.get("additionalProperty") or []) + [
            {"@type": "PropertyValue", "name": "Strength", "value": product["strength"]}
        ]
    if product.get("pack_size"):
        data["additionalProperty"] = (data.get("additionalProperty") or []) + [
            {"@type": "PropertyValue", "name": "Pack size", "value": product["pack_size"]}
        ]
    # Deliberately no `offers`: this site is enquiry-only, not a shop.
    return {k: v for k, v in data.items() if v not in (None, "", [], {})}


def organization_jsonld(site: dict[str, Any], base_url: str) -> dict[str, Any]:
    data = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": site.get("legal_name"),
        "alternateName": site.get("company_name"),
        "url": base_url.rstrip("/"),
        "identifier": site.get("gstin"),
        "email": site.get("email") or None,
        "telephone": site.get("phone") or None,
        "address": {
            "@type": "PostalAddress",
            "streetAddress": site.get("address_line1"),
            "addressLocality": site.get("city"),
            "addressRegion": site.get("state"),
            "postalCode": site.get("pincode"),
            "addressCountry": "IN",
        },
        "contactPoint": [
            {
                "@type": "ContactPoint",
                "contactType": "sales",
                "telephone": site.get("phone"),
                "email": site.get("email"),
                "areaServed": "IN",
                "availableLanguage": ["en", "hi", "mr"],
            }
        ]
        if site.get("phone") or site.get("email")
        else None,
    }
    return {k: v for k, v in data.items() if v not in (None, "", [], {})}


def website_jsonld(base_url: str, site_name: str) -> dict[str, Any]:
    base = base_url.rstrip("/")
    return {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": site_name,
        "url": base,
        "potentialAction": {
            "@type": "SearchAction",
            "target": f"{base}/products?q={{search_term_string}}",
            "query-input": "required name=search_term_string",
        },
    }


def breadcrumb_jsonld(items: list[tuple[str, str]]) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": url}
            for i, (name, url) in enumerate(items)
        ],
    }
