"""Create the single administrator account.

Usage (from the backend/ folder):
    python -m scripts.seed            # create admin if missing
    python -m scripts.seed --reset    # also reset the password
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings  # noqa: E402
from app.db import admin_users, ensure_indexes, utcnow  # noqa: E402
from app.security import hash_password  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="reset the existing admin password")
    args = parser.parse_args()

    if not settings.admin_email or not settings.admin_password:
        print("Set ADMIN_EMAIL and ADMIN_PASSWORD in backend/.env first.")
        return 2
    if len(settings.admin_password) < 10:
        print("ADMIN_PASSWORD must be at least 10 characters.")
        return 2

    ensure_indexes()
    email = settings.admin_email.lower()
    existing = admin_users().find_one({"email": email})
    if existing and not args.reset:
        print(f"Administrator {email} already exists. Use --reset to change the password.")
        return 0
    if existing:
        admin_users().update_one(
            {"_id": existing["_id"]},
            {"$set": {"password_hash": hash_password(settings.admin_password), "updated_at": utcnow()},
             "$inc": {"token_version": 1}},
        )
        print(f"Password reset for {email}.")
        return 0

    admin_users().insert_one(
        {
            "email": email,
            "name": "Administrator",
            "password_hash": hash_password(settings.admin_password),
            "is_active": True,
            "role": "admin",
            "token_version": 1,
            "created_at": utcnow(),
            "last_login_at": None,
        }
    )
    print(f"Created administrator {email}.")
    print("Sign in at /admin/login and change the password from Settings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
