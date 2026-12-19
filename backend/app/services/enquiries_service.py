"""Enquiry intake, notification (never blocking the save) and admin queries."""
from __future__ import annotations

import csv
import io
import os
import secrets
import smtplib
from datetime import date, datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any, Optional

from bson import ObjectId
from fastapi import HTTPException, status

from ..config import settings
from ..db import enquiries, products, utcnow
from ..schemas import EnquiryIn, EnquiryUpdate


def _reference_number() -> str:
    stamp = utcnow().strftime("%y%m%d")
    while True:
        ref = f"SZ-{stamp}-{secrets.token_hex(2).upper()}"
        if not enquiries().find_one({"reference_number": ref}, {"_id": 1}):
            return ref


def _product_snapshot(product_id: Optional[str]) -> tuple[Optional[ObjectId], str | None, str | None]:
    if not product_id:
        return None, None, None
    doc = products().find_one({"_id": ObjectId(product_id)})
    if not doc:
        return None, None, None
    return doc["_id"], doc.get("name"), f"{settings.site_url.rstrip('/')}/products/{doc.get('slug')}"


def create_enquiry(payload: EnquiryIn, source: str = "contact") -> dict[str, Any]:
    """Save first, notify second: an email failure can never lose an enquiry."""
    pid, pname, purl = _product_snapshot(payload.product_id)
    now = utcnow()
    doc: dict[str, Any] = {
        "reference_number": _reference_number(),
        "customer_name": payload.customer_name,
        "company_name": payload.company_name,
        "phone": payload.phone,
        "email": str(payload.email).lower(),
        "subject": payload.subject or (f"Product enquiry: {pname}" if pname else "Website enquiry"),
        "message": payload.message,
        "product_id": pid,
        "product_name": pname,
        "product_url": purl,
        "status": "NEW",
        "admin_notes": "",
        "source": "product" if pid else source,
        "privacy_consent": True,
        "ip_hash": None,
        "notification_status": "PENDING",
        "created_at": now,
        "updated_at": now,
    }
    result = enquiries().insert_one(doc)
    doc["_id"] = result.inserted_id
    status_value = notify_new_enquiry(doc)
    enquiries().update_one({"_id": result.inserted_id}, {"$set": {"notification_status": status_value}})
    doc["notification_status"] = status_value
    return doc


def notify_new_enquiry(doc: dict[str, Any]) -> str:
    """Send an optional SMTP notification. Returns SENT / SKIPPED / FAILED."""
    host = os.getenv("SMTP_HOST", "").strip()
    to_addr = os.getenv("ENQUIRY_NOTIFICATION_EMAIL", "").strip()
    from_addr = os.getenv("SMTP_FROM", "").strip() or os.getenv("SMTP_USER", "").strip()
    if not host or not to_addr or not from_addr:
        return "SKIPPED"
    try:
        msg = EmailMessage()
        msg["Subject"] = f"[Sanzira enquiry] {doc['reference_number']} — {doc['subject']}"
        msg["From"] = from_addr
        msg["To"] = to_addr
        lines = [
            f"Reference: {doc['reference_number']}",
            f"Name: {doc['customer_name']}",
            f"Company: {doc.get('company_name') or '-'}",
            f"Phone: {doc['phone']}",
            f"Email: {doc['email']}",
            f"Product: {doc.get('product_name') or '-'}",
            f"Product URL: {doc.get('product_url') or '-'}",
            "",
            doc["message"],
        ]
        msg.set_content("\n".join(lines))
        port = int(os.getenv("SMTP_PORT", "587"))
        with smtplib.SMTP(host, port, timeout=8) as smtp:
            smtp.starttls()
            user = os.getenv("SMTP_USER", "")
            password = os.getenv("SMTP_PASSWORD", "")
            if user and password:
                smtp.login(user, password)
            smtp.send_message(msg)
        return "SENT"
    except Exception:
        # Deliberately swallowed: the enquiry is already persisted.
        return "FAILED"


def serialize(doc: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(doc["_id"]),
        "reference_number": doc.get("reference_number", ""),
        "customer_name": doc.get("customer_name", ""),
        "company_name": doc.get("company_name", ""),
        "phone": doc.get("phone", ""),
        "email": doc.get("email", ""),
        "subject": doc.get("subject", ""),
        "message": doc.get("message", ""),
        "product_id": str(doc["product_id"]) if doc.get("product_id") else None,
        "product_name": doc.get("product_name"),
        "product_url": doc.get("product_url"),
        "status": doc.get("status", "NEW"),
        "admin_notes": doc.get("admin_notes", ""),
        "source": doc.get("source", "contact"),
        "created_at": doc.get("created_at"),
        "updated_at": doc.get("updated_at"),
    }


def list_enquiries(
    *,
    q: str | None = None,
    status_filter: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    query: dict[str, Any] = {}
    if status_filter and status_filter != "ALL":
        query["status"] = status_filter
    if q:
        import re

        rx = {"$regex": re.escape(q.strip()[:80]), "$options": "i"}
        query["$or"] = [
            {"customer_name": rx}, {"phone": rx}, {"email": rx},
            {"reference_number": rx}, {"company_name": rx}, {"subject": rx},
        ]
    if date_from or date_to:
        rng: dict[str, Any] = {}
        try:
            if date_from:
                rng["$gte"] = datetime.strptime(date_from, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            if date_to:
                rng["$lte"] = datetime.strptime(date_to, "%Y-%m-%d").replace(tzinfo=timezone.utc) + timedelta(days=1)
        except ValueError:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Dates must be YYYY-MM-DD.")
        if rng:
            query["created_at"] = rng
    page = max(1, page)
    page_size = max(1, min(page_size, 100))
    total = enquiries().count_documents(query)
    cursor = enquiries().find(query).sort("created_at", -1).skip((page - 1) * page_size).limit(page_size)
    return {
        "items": [serialize(d) for d in cursor],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": max(1, -(-total // page_size)),
    }


def update_enquiry(enquiry_id: str, payload: EnquiryUpdate) -> dict[str, Any]:
    if not ObjectId.is_valid(enquiry_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Enquiry not found.")
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Nothing to update.")
    updates["updated_at"] = utcnow()
    result = enquiries().find_one_and_update(
        {"_id": ObjectId(enquiry_id)}, {"$set": updates}, return_document=True
    )
    if not result:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Enquiry not found.")
    return serialize(result)


def get_enquiry(enquiry_id: str) -> dict[str, Any]:
    if not ObjectId.is_valid(enquiry_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Enquiry not found.")
    doc = enquiries().find_one({"_id": ObjectId(enquiry_id)})
    if not doc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Enquiry not found.")
    return serialize(doc)


def delete_enquiry(enquiry_id: str) -> dict[str, Any]:
    """Hard delete: enquiries hold personal data, so spam must be removable."""
    if not ObjectId.is_valid(enquiry_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Enquiry not found.")
    result = enquiries().delete_one({"_id": ObjectId(enquiry_id)})
    if not result.deleted_count:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Enquiry not found.")
    return {"id": enquiry_id, "deleted": True}


def export_csv(q: str | None = None, status_filter: str | None = None) -> str:
    data = list_enquiries(q=q, status_filter=status_filter, page=1, page_size=100)
    rows = data["items"]
    # page through everything (bounded to 5000 rows for safety)
    while data["page"] < data["pages"] and len(rows) < 5000:
        data = list_enquiries(q=q, status_filter=status_filter, page=data["page"] + 1, page_size=100)
        rows += data["items"]
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Reference", "Created (UTC)", "Status", "Customer", "Company", "Phone", "Email",
        "Subject", "Product", "Product URL", "Message", "Admin notes",
    ])
    for r in rows:
        created = r.get("created_at")
        writer.writerow([
            r["reference_number"],
            created.strftime("%Y-%m-%d %H:%M") if isinstance(created, datetime) else "",
            r["status"], r["customer_name"], r["company_name"], r["phone"], r["email"],
            r["subject"], r["product_name"] or "", r["product_url"] or "",
            r["message"].replace("\n", " "), r["admin_notes"].replace("\n", " "),
        ])
    return buf.getvalue()


def stats() -> dict[str, int]:
    def count(**kw):
        return enquiries().count_documents(kw)

    return {
        "new": count(status="NEW"),
        "total": enquiries().count_documents({}),
        "contacted": count(status="CONTACTED"),
        "resolved": count(status="RESOLVED"),
        "archived": count(status="ARCHIVED"),
    }
