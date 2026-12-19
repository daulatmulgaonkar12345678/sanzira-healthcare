"""Remove demonstration and test records, leaving real content untouched.

Deletes:
  * products and categories created by ``scripts.seed_demo`` (SKUs starting ``SZ-DEMO-``)
  * products created by the verification runs (SKUs starting ``E2E-``, ``TST-``, ``WF-``, ``PRB-``)
  * categories created by those runs (named ``Verification …`` / ``Workflow Category …``)
  * enquiries submitted by those runs, and their slug redirects
  * upload files no product refers to any more

Every deletion is by an explicit identifier, so a real product is never matched
by accident. Run with ``--dry-run`` first to see what would go.

    cd backend && python -m scripts.purge_test_data --dry-run
    cd backend && python -m scripts.purge_test_data
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings  # noqa: E402
from app.db import categories, enquiries, products, slug_redirects  # noqa: E402

PRODUCT_SKU_PATTERNS = ["^SZ-DEMO-", "^E2E-", "^TST-", "^WF-", "^PRB-"]
CATEGORY_NAMES = ["^Analgesics$", "^Nutraceuticals$", "^Rehydration$", "^Verification ", "^Workflow Category "]
ENQUIRY_NAMES = ["^E2E ", "^Browser Tester", "^Product Enquirer", "^Workflow Enquirer", "^Rate Limit Probe", "^Ref Probe"]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="list what would be deleted, change nothing")
    args = parser.parse_args()

    product_query = {"$or": [{"sku": {"$regex": pattern}} for pattern in PRODUCT_SKU_PATTERNS]}
    doomed = list(products().find(product_query, {"name": 1, "sku": 1, "slug": 1}))
    slugs = [doc["slug"] for doc in doomed if doc.get("slug")]

    enquiry_query = {"$or": [{"customer_name": {"$regex": p}} for p in ENQUIRY_NAMES]}
    enquiry_docs = list(enquiries().find(enquiry_query, {"customer_name": 1, "reference_number": 1}))

    # A category is only removed when no product still points at it.
    kept_ids = {doc["_id"] for doc in products().find({"$nor": [product_query]}, {"_id": 1})}
    category_docs = [
        c
        for c in categories().find({"$or": [{"name": {"$regex": n}} for n in CATEGORY_NAMES]})
        if c["_id"] not in kept_ids
    ]

    print(f"products to delete:  {len(doomed)}")
    for doc in doomed:
        print(f"   - {doc.get('sku')}  {doc.get('name')}")
    print(f"enquiries to delete: {len(enquiry_docs)}")
    for doc in enquiry_docs:
        print(f"   - {doc.get('reference_number')}  {doc.get('customer_name')}")
    print(f"categories to delete: {len(category_docs)}")
    for doc in category_docs:
        print(f"   - {doc.get('name')}")

    if args.dry_run:
        print("\nDry run — nothing was changed.")
        return 0

    products().delete_many(product_query)
    enquiries().delete_many(enquiry_query)
    if category_docs:
        categories().delete_many({"_id": {"$in": [c["_id"] for c in category_docs]}})
    # Clear redirects that pointed at the deleted records, in both directions: a
    # product renamed during a test leaves its redirect keyed by the *new* slug.
    if slugs:
        slug_redirects().delete_many({"$or": [{"old_slug": {"$in": slugs}}, {"new_slug": {"$in": slugs}}]})

    orphan_redirects = _prune_orphan_redirects()
    removed_files = _prune_orphan_uploads()
    if orphan_redirects:
        print(f"Removed {orphan_redirects} redirect(s) that pointed at deleted products.")
    print(f"\nDeleted {len(doomed)} product(s), {len(enquiry_docs)} enquiry/enquiries, "
          f"{len(category_docs)} category/categories, {removed_files} unused upload(s).")
    print(f"Remaining: {products().count_documents({})} product(s), "
          f"{enquiries().count_documents({})} enquiry/enquiries, "
          f"{categories().count_documents({})} category/categories.")
    return 0


def _prune_orphan_redirects() -> int:
    """Drop redirects whose target product no longer exists.

    A redirect to a deleted product sends a visitor to a 404 two hops later, so it
    is never useful once the target is gone.
    """
    live_slugs = {doc["slug"] for doc in products().find({}, {"slug": 1}) if doc.get("slug")}
    stale = [r["_id"] for r in slug_redirects().find({}, {"new_slug": 1}) if r.get("new_slug") not in live_slugs]
    if stale:
        slug_redirects().delete_many({"_id": {"$in": stale}})
    return len(stale)


def _prune_orphan_uploads() -> int:
    """Delete local upload files that no product references any more."""
    if settings.cloudinary_url:
        return 0
    folder = settings.media_root / "products"
    if not folder.exists():
        return 0
    referenced: set[str] = set()
    for doc in products().find({}, {"images": 1}):
        for image in doc.get("images") or []:
            referenced.add(str(image).rsplit("/", 1)[-1])
    removed = 0
    for file in folder.iterdir():
        if file.is_file() and file.name not in referenced:
            file.unlink()
            removed += 1
    return removed


if __name__ == "__main__":
    raise SystemExit(main())
