"""Optional demonstration catalogue — NEVER run this against production.

It exists so a fresh local environment has a few products to look at while the
site is being reviewed. Every record is labelled as a demonstration record and
carries no therapeutic claims. Delete the records from the admin, or drop the
database, before going live.

Usage (from the backend/ folder):
    python -m scripts.seed_demo             # create the three demonstration products
    python -m scripts.seed_demo --remove    # delete every demo record and its category
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db import categories, ensure_indexes, products, slug_redirects, utcnow  # noqa: E402
from app.schemas import ProductCreate  # noqa: E402
from app.services import products_service  # noqa: E402
from app.seo import slugify  # noqa: E402

CATEGORIES = [
    ("Analgesics", "Pain and fever relief formulations."),
    ("Nutraceuticals", "Vitamin and mineral supplements."),
    ("Rehydration", "Oral rehydration and electrolyte products."),
]

DEMO = [
    {
        "name": "Paracetamol 500 mg Tablets",
        "sku": "SZ-DEMO-001",
        "category": "Analgesics",
        "product_type": "Tablet",
        "composition": "Paracetamol IP 500 mg",
        "strength": "500 mg",
        "formulation": "Film-coated tablet",
        "pack_size": "10 x 10 tablets",
        "short_description": "Demonstration record. Paracetamol 500 mg film-coated tablets in a 10 x 10 blister pack.",
        "description": (
            "Demonstration record created for the Sanzira catalogue review.\n\n"
            "Paracetamol 500 mg film-coated tablets supplied in 10 x 10 blister strips. "
            "Consumers should read the pack label and consult a registered pharmacist or physician before use."
        ),
        "custom_fields": [
            {"label": "Shelf Life", "value": "24 Months"},
            {"label": "Storage", "value": "Store below 25°C, protected from light"},
            {"label": "Packaging", "value": "10 x 10 tablets in a carton"},
            {"label": "Data Status", "value": "Demonstration record — verify before publishing"},
        ],
        "is_featured": True,
    },
    {
        "name": "Vitamin C 500 mg Chewable Tablets",
        "sku": "SZ-DEMO-002",
        "category": "Nutraceuticals",
        "product_type": "Chewable tablet",
        "composition": "Ascorbic acid 500 mg",
        "strength": "500 mg",
        "formulation": "Chewable tablet",
        "pack_size": "60 tablets",
        "short_description": "Demonstration record. Orange-flavoured chewable vitamin C tablets in a 60-tablet bottle.",
        "description": (
            "Demonstration record created for the Sanzira catalogue review.\n\n"
            "Orange-flavoured chewable tablets containing ascorbic acid 500 mg, supplied in a "
            "60-tablet bottle. Not a substitute for a balanced diet."
        ),
        "custom_fields": [
            {"label": "Flavour", "value": "Orange"},
            {"label": "Pack Type", "value": "Bottle"},
            {"label": "Volume", "value": "60 tablets"},
            {"label": "Data Status", "value": "Demonstration record — verify before publishing"},
        ],
        "is_featured": True,
    },
    {
        "name": "Oral Rehydration Salts Powder",
        "sku": "SZ-DEMO-003",
        "category": "Rehydration",
        "product_type": "Powder for oral solution",
        "composition": "Sodium chloride, potassium chloride, sodium citrate, glucose",
        "strength": "21.8 g per sachet",
        "formulation": "Powder for oral solution",
        "pack_size": "10 sachets",
        "short_description": "Demonstration record. Oral rehydration salts, 21.8 g sachets, supplied in a 10-sachet carton.",
        "description": (
            "Demonstration record created for the Sanzira catalogue review.\n\n"
            "Oral rehydration salts in 21.8 g sachets, supplied in a carton of ten. "
            "Preparation instructions are printed on the pack; follow them exactly."
        ),
        "custom_fields": [
            {"label": "Sachet Size", "value": "21.8 g"},
            {"label": "Preparation", "value": "Dissolve one sachet in 200 ml of drinking water"},
            {"label": "Data Status", "value": "Demonstration record — verify before publishing"},
        ],
        "is_featured": False,
    },
]


DEMO_SKU_PREFIX = "SZ-DEMO-"


def remove_demo() -> int:
    """Delete every demonstration record and the demo category left empty by it."""
    ensure_indexes()
    demo = list(products().find({"sku": {"$regex": f"^{DEMO_SKU_PREFIX}"}}, {"slug": 1, "name": 1}))
    if not demo:
        print("No demo records found.")
        return 0
    slugs = [doc["slug"] for doc in demo if doc.get("slug")]
    products().delete_many({"sku": {"$regex": f"^{DEMO_SKU_PREFIX}"}})
    # Old URLs of the deleted demos must not 404 for a while by accident.
    slug_redirects().delete_many({"old_slug": {"$in": slugs}})
    removed_categories = []
    for name, _ in CATEGORIES:
        category = categories().find_one({"name": name})
        if not category:
            continue
        still_used = products().count_documents({"category_id": category["_id"], "deleted_at": None})
        if not still_used:
            categories().delete_one({"_id": category["_id"]})
            removed_categories.append(name)
    print(f"Deleted {len(demo)} demo product(s): " + ", ".join(doc["name"] for doc in demo))
    if removed_categories:
        print("Deleted unused demo categories: " + ", ".join(removed_categories))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--remove", action="store_true", help="delete the demo products and their categories")
    args = parser.parse_args()
    if args.remove:
        return remove_demo()

    ensure_indexes()
    if products().count_documents({"deleted_at": None}) > 0:
        print("Products already exist — demo seed skipped so real records are never mixed in.")
        return 0

    by_name: dict[str, str] = {}
    for name, description in CATEGORIES:
        existing = categories().find_one({"slug": slugify(name)})
        if existing:
            by_name[name] = str(existing["_id"])
            continue
        result = categories().insert_one(
            {
                "name": name,
                "slug": slugify(name),
                "description": description,
                "sort_order": 0,
                "is_active": True,
                "created_at": utcnow(),
                "updated_at": utcnow(),
            }
        )
        by_name[name] = str(result.inserted_id)

    for item in DEMO:
        payload = ProductCreate(
            **{k: v for k, v in item.items() if k != "category"},
            category_id=by_name.get(item["category"]),
            publication_status="PUBLISHED",
            compliance_status="APPROVED",
        )
        created = products_service.create_product(payload, "seed-demo")
        print(f"created {created['name']} -> /products/{created['slug']}")

    print("\nDemo catalogue created. Remove it before going live: it is sample data, not company product data.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
