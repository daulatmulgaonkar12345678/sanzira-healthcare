"""Pydantic schemas: one place for validation and the public/admin shapes."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Annotated, Any, Literal, Optional

from bson import ObjectId
from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

PUBLICATION = Literal["DRAFT", "PUBLISHED", "ARCHIVED"]
ENQUIRY_STATUS = Literal["NEW", "CONTACTED", "RESOLVED", "ARCHIVED"]
COMPLIANCE = Literal["PENDING", "APPROVED", "HOLD"]
SCHEDULE = Literal["NONE", "H", "H1", "X", "OTC"]


def _object_id(value: Any) -> str:
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, str) and ObjectId.is_valid(value):
        return value
    raise ValueError("Invalid ObjectId")


ObjectIdStr = Annotated[str, BeforeValidator(_object_id)]
PHONE_RE = re.compile(r"^[0-9+\-() ]{7,20}$")


def _clean_phone(value: str) -> str:
    digits = re.sub(r"[^0-9]", "", value or "")
    if not PHONE_RE.match(value or "") or not (7 <= len(digits) <= 15):
        raise ValueError("Enter a valid phone number (7-15 digits).")
    return (value or "").strip()


Phone = Annotated[str, AfterValidator(_clean_phone)]


# --------------------------------------------------------------------------- #
# Categories
# --------------------------------------------------------------------------- #
class CategoryIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=2, max_length=80)
    description: str = Field(default="", max_length=400)
    slug: Optional[str] = Field(default=None, max_length=80)
    sort_order: int = 0
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        return re.sub(r"\s+", " ", v).strip()


class CategoryOut(BaseModel):
    id: str
    name: str
    slug: str
    description: str = ""
    sort_order: int = 0
    is_active: bool = True
    product_count: int = 0


# --------------------------------------------------------------------------- #
# Products
# --------------------------------------------------------------------------- #
class CustomField(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: str = Field(min_length=1, max_length=60)
    value: str = Field(min_length=1, max_length=300)

    @field_validator("label", "value")
    @classmethod
    def _strip(cls, v: str) -> str:
        return re.sub(r"\s+", " ", str(v)).strip()


class ProductBase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=2, max_length=140)
    sku: str = Field(min_length=2, max_length=40)
    brand: str = Field(default="", max_length=80)
    manufacturer: str = Field(default="", max_length=120)
    category_id: Optional[str] = None
    product_type: str = Field(default="", max_length=80)
    composition: str = Field(default="", max_length=400)
    strength: str = Field(default="", max_length=120)
    formulation: str = Field(default="", max_length=80)
    short_description: str = Field(default="", max_length=300)
    description: str = Field(default="", max_length=6000)
    images: list[str] = Field(default_factory=list, max_length=12)
    pack_size: str = Field(default="", max_length=80)
    price: Optional[float] = Field(default=None, ge=0, le=10_000_000)
    show_price: bool = False
    currency: str = "INR"
    custom_fields: list[CustomField] = Field(default_factory=list, max_length=40)
    publication_status: PUBLICATION = "DRAFT"
    is_featured: bool = False
    prescription_required: bool = False
    schedule_class: SCHEDULE = "NONE"
    compliance_status: COMPLIANCE = "PENDING"
    # Optional manual overrides; empty means "generate automatically".
    seo_title: Optional[str] = Field(default=None, max_length=90)
    seo_description: Optional[str] = Field(default=None, max_length=200)
    slug: Optional[str] = Field(default=None, max_length=90)

    @field_validator("name", "sku", "brand", "manufacturer", "composition", "strength",
                     "formulation", "pack_size", "product_type")
    @classmethod
    def _normalise(cls, v: str) -> str:
        return re.sub(r"\s+", " ", str(v or "")).strip()

    @field_validator("sku")
    @classmethod
    def _sku_shape(cls, v: str) -> str:
        if not re.match(r"^[A-Za-z0-9\-_/]+$", v):
            raise ValueError("SKU may only contain letters, numbers, hyphen, underscore or slash.")
        return v.upper()

    @field_validator("short_description", "description")
    @classmethod
    def _desc(cls, v: str) -> str:
        return str(v or "").replace("\r\n", "\n").strip()

    @field_validator("images")
    @classmethod
    def _images(cls, v: list[str]) -> list[str]:
        cleaned: list[str] = []
        for url in v:
            url = str(url or "").strip()
            if not url:
                continue
            if not re.match(r"^(https?://|/media/|/images/)", url):
                raise ValueError("Image must be an https URL or an uploaded /media path.")
            if url not in cleaned:
                cleaned.append(url)
        return cleaned

    @field_validator("category_id")
    @classmethod
    def _category(cls, v: Optional[str]) -> Optional[str]:
        if v in (None, "", "null"):
            return None
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid category.")
        return v

    @field_validator("custom_fields")
    @classmethod
    def _custom_unique(cls, v: list[CustomField]) -> list[CustomField]:
        seen: set[str] = set()
        for f in v:
            key = f.label.lower()
            if key in seen:
                raise ValueError(f'Custom field "{f.label}" is defined twice.')
            seen.add(key)
        return v

    @model_validator(mode="after")
    def _price_needs_value(self):
        if self.show_price and self.price is None:
            raise ValueError("Enter a price or turn off price display.")
        return self

    @model_validator(mode="after")
    def _publish_requires_content(self):
        if self.publication_status == "PUBLISHED":
            if not self.short_description and not self.description:
                raise ValueError("A published product needs a description.")
        return self

    @model_validator(mode="after")
    def _compliance_gate(self):
        # Regulated products cannot be published before compliance review.
        from .config import settings

        if (
            settings.require_compliance_approval
            and self.publication_status == "PUBLISHED"
            and self.compliance_status != "APPROVED"
            and (self.prescription_required or self.schedule_class in {"H", "H1", "X"})
        ):
            raise ValueError(
                "Prescription / Schedule H, H1 or X products need compliance approval before publishing."
            )
        return self


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    """Partial update; omitted fields keep their stored value."""
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(default=None, min_length=2, max_length=140)
    sku: Optional[str] = Field(default=None, min_length=2, max_length=40)
    brand: Optional[str] = Field(default=None, max_length=80)
    manufacturer: Optional[str] = Field(default=None, max_length=120)
    category_id: Optional[str] = None
    product_type: Optional[str] = Field(default=None, max_length=80)
    composition: Optional[str] = Field(default=None, max_length=400)
    strength: Optional[str] = Field(default=None, max_length=120)
    formulation: Optional[str] = Field(default=None, max_length=80)
    short_description: Optional[str] = Field(default=None, max_length=300)
    description: Optional[str] = Field(default=None, max_length=6000)
    images: Optional[list[str]] = Field(default=None, max_length=12)
    pack_size: Optional[str] = Field(default=None, max_length=80)
    price: Optional[float] = Field(default=None, ge=0, le=10_000_000)
    show_price: Optional[bool] = None
    currency: Optional[str] = None
    custom_fields: Optional[list[CustomField]] = Field(default=None, max_length=40)
    publication_status: Optional[PUBLICATION] = None
    is_featured: Optional[bool] = None
    prescription_required: Optional[bool] = None
    schedule_class: Optional[SCHEDULE] = None
    compliance_status: Optional[COMPLIANCE] = None
    seo_title: Optional[str] = Field(default=None, max_length=90)
    seo_description: Optional[str] = Field(default=None, max_length=200)
    slug: Optional[str] = Field(default=None, max_length=90)
    regenerate_seo: bool = False

    _normalise = field_validator("name", "sku", "brand", "manufacturer", "composition",
                                 "strength", "formulation", "pack_size", "product_type")(
        lambda v: re.sub(r"\s+", " ", str(v or "")).strip() if isinstance(v, str) else v
    )

    @field_validator("images")
    @classmethod
    def _images(cls, v):
        if v is None:
            return v
        return ProductBase._images(v)  # type: ignore[attr-defined]

    @field_validator("custom_fields")
    @classmethod
    def _cf(cls, v):
        if v is None:
            return v
        return ProductBase._custom_unique(v)  # type: ignore[attr-defined]


class ProductOut(BaseModel):
    id: str
    name: str
    slug: str
    sku: str
    brand: str = ""
    manufacturer: str = ""
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    product_type: str = ""
    composition: str = ""
    strength: str = ""
    formulation: str = ""
    short_description: str = ""
    description: str = ""
    images: list[str] = Field(default_factory=list)
    pack_size: str = ""
    price: Optional[float] = None
    show_price: bool = False
    currency: str = "INR"
    custom_fields: list[dict[str, str]] = Field(default_factory=list)
    seo: dict[str, Any] = Field(default_factory=dict)
    publication_status: str = "DRAFT"
    is_featured: bool = False
    prescription_required: bool = False
    schedule_class: str = "NONE"
    compliance_status: str = "PENDING"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    published_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None


class ProductListOut(BaseModel):
    items: list[ProductOut]
    total: int
    page: int
    page_size: int
    pages: int


# --------------------------------------------------------------------------- #
# Auth
# --------------------------------------------------------------------------- #
class LoginIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class AdminOut(BaseModel):
    id: str
    email: str
    name: str = "Administrator"
    last_login_at: Optional[datetime] = None


# --------------------------------------------------------------------------- #
# Enquiries
# --------------------------------------------------------------------------- #
class EnquiryIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    customer_name: str = Field(min_length=2, max_length=120)
    company_name: str = Field(default="", max_length=140)
    phone: Phone
    email: EmailStr
    subject: str = Field(default="", max_length=160)
    message: str = Field(min_length=10, max_length=3000)
    product_id: Optional[str] = None
    privacy_consent: bool
    # honeypot: real users leave this empty
    website: str = Field(default="", max_length=100)

    @field_validator("customer_name", "company_name", "subject")
    @classmethod
    def _strip(cls, v: str) -> str:
        return re.sub(r"\s+", " ", str(v or "")).strip()

    @field_validator("message")
    @classmethod
    def _msg(cls, v: str) -> str:
        return str(v or "").strip()

    @field_validator("privacy_consent")
    @classmethod
    def _consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Please accept the privacy policy to continue.")
        return v

    @field_validator("product_id")
    @classmethod
    def _pid(cls, v: Optional[str]) -> Optional[str]:
        if v in (None, "", "null"):
            return None
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid product reference.")
        return v


class EnquiryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Optional[ENQUIRY_STATUS] = None
    admin_notes: Optional[str] = Field(default=None, max_length=4000)


class EnquiryOut(BaseModel):
    id: str
    reference_number: str
    customer_name: str
    company_name: str = ""
    phone: str
    email: str
    subject: str = ""
    message: str
    product_id: Optional[str] = None
    product_name: Optional[str] = None
    product_url: Optional[str] = None
    status: str
    admin_notes: str = ""
    source: str = "contact"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class EnquiryListOut(BaseModel):
    items: list[EnquiryOut]
    total: int
    page: int
    page_size: int
    pages: int


class EnquirySubmitted(BaseModel):
    reference_number: str
    message: str


# --------------------------------------------------------------------------- #
# Settings / stats
# --------------------------------------------------------------------------- #
class SiteSettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    company_name: str = Field(default="SANZIRA HEALTHCARE PRIVATE LIMITED", max_length=160)
    legal_name: str = Field(default="SANZIRA HEALTHCARE PRIVATE LIMITED", max_length=160)
    gstin: str = Field(default="27ABSCS5154K1ZM", max_length=20)
    phone: str = Field(default="", max_length=20)
    alt_phone: str = Field(default="", max_length=20)
    email: str = Field(default="", max_length=160)
    address_line1: str = Field(default="", max_length=240)
    address_line2: str = Field(default="", max_length=240)
    city: str = Field(default="Pune", max_length=80)
    state: str = Field(default="Maharashtra", max_length=80)
    pincode: str = Field(default="411046", max_length=10)
    country: str = Field(default="India", max_length=60)
    tagline: str = Field(default="", max_length=200)
    intro: str = Field(default="", max_length=1200)
    business_hours: str = Field(default="", max_length=160)
    enquiry_notification_email: str = Field(default="", max_length=160)
    map_url: str = Field(default="", max_length=400)
    social_linkedin: str = Field(default="", max_length=200)

    @field_validator("phone", "alt_phone", "email", "gstin", "pincode")
    @classmethod
    def _strip(cls, v: str) -> str:
        return str(v or "").strip()

    @field_validator("gstin")
    @classmethod
    def _gstin(cls, v: str) -> str:
        if v and not re.match(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$", v):
            raise ValueError("GSTIN format looks invalid.")
        return v

    @field_validator("pincode")
    @classmethod
    def _pin(cls, v: str) -> str:
        if v and not re.match(r"^[1-9][0-9]{5}$", v):
            raise ValueError("PIN code must be 6 digits.")
        return v

    @field_validator("email", "enquiry_notification_email")
    @classmethod
    def _email(cls, v: str) -> str:
        if v and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", v):
            raise ValueError("Enter a valid email address.")
        return v.lower()


class DashboardStats(BaseModel):
    total_products: int
    published_products: int
    draft_products: int
    archived_products: int
    featured_products: int
    new_enquiries: int
    total_enquiries: int
    contacted_enquiries: int
    resolved_enquiries: int
    archived_enquiries: int
    categories: int
    recent_products: list[dict[str, Any]] = Field(default_factory=list)
    recent_enquiries: list[dict[str, Any]] = Field(default_factory=list)
    seo_issues: list[dict[str, Any]] = Field(default_factory=list)


class PasswordChangeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current_password: str
    new_password: str = Field(min_length=10, max_length=200)

    @field_validator("new_password")
    @classmethod
    def _strong(cls, v: str) -> str:
        if not re.search(r"[A-Za-z]", v) or not re.search(r"[0-9]", v):
            raise ValueError("Use at least 10 characters with letters and numbers.")
        return v
