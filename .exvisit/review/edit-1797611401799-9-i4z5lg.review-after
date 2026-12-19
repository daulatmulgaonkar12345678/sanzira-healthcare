"""Website settings: one document, admin editable, safe defaults from the GST record."""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from ..db import website_settings, utcnow
from ..schemas import SiteSettingsIn

DEFAULT_SETTINGS: dict[str, Any] = {
    "key": "site",
    "company_name": "SANZIRA HEALTHCARE PRIVATE LIMITED",
    "legal_name": "SANZIRA HEALTHCARE PRIVATE LIMITED",
    "gstin": "27ABSCS5154K1ZM",
    "phone": "",
    "alt_phone": "",
    "email": "",
    "address_line1": "Sr. No. 6/1A, Kedareshor Park, Khopadenagar Gujarniba Road",
    "address_line2": "Ambegaon BK, Haveli, Pune",
    "city": "Pune",
    "state": "Maharashtra",
    "pincode": "411046",
    "country": "India",
    "tagline": "Pharmaceutical products and formulations",
    "intro": (
        "SANZIRA HEALTHCARE PRIVATE LIMITED is a pharmaceutical company based in Pune, "
        "Maharashtra. This catalogue publishes verified product information — composition, "
        "strength, formulation and packing — and lets pharmacies, distributors and clinicians "
        "request information directly from our team."
    ),
    "business_hours": "",
    "enquiry_notification_email": "",
    "map_url": "",
    "social_linkedin": "",
    "updated_at": None,
}


def get_settings_doc() -> dict[str, Any]:
    doc = website_settings().find_one({"key": "site"})
    if not doc:
        doc = deepcopy(DEFAULT_SETTINGS)
        doc["updated_at"] = utcnow()
        website_settings().update_one({"key": "site"}, {"$set": doc}, upsert=True)
    merged = {**DEFAULT_SETTINGS, **{k: v for k, v in doc.items() if v is not None}}
    merged["_id"] = doc.get("_id")
    return merged


def update_settings(payload: SiteSettingsIn, admin_email: str) -> dict[str, Any]:
    data = payload.model_dump()
    data["key"] = "site"
    data["updated_at"] = utcnow()
    data["updated_by"] = admin_email
    website_settings().update_one({"key": "site"}, {"$set": data}, upsert=True)
    return get_settings_doc()


def public_settings() -> dict[str, Any]:
    doc = get_settings_doc()
    fields = [
        "company_name", "legal_name", "gstin", "phone", "alt_phone", "email",
        "address_line1", "address_line2", "city", "state", "pincode", "country",
        "tagline", "intro", "business_hours", "map_url", "social_linkedin",
    ]
    return {f: doc.get(f, "") for f in fields}


def full_address(doc: dict[str, Any] | None = None) -> str:
    d = doc or get_settings_doc()
    parts = [
        d.get("address_line1", ""),
        d.get("address_line2", ""),
        d.get("city", ""),
        d.get("state", ""),
        d.get("pincode", ""),
        d.get("country", ""),
    ]
    return ", ".join([p for p in parts if p])
