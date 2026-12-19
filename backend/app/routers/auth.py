"""Admin authentication: one account, httpOnly cookie session, rate limited."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from ..config import settings
from ..db import admin_users, utcnow
from ..schemas import AdminOut, LoginIn, PasswordChangeIn
from ..security import (
    AdminDep,
    create_token,
    hash_password,
    rate_limit,
    same_origin_guard,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"], dependencies=[Depends(same_origin_guard)])


def _serialize(admin: dict) -> AdminOut:
    return AdminOut(
        id=str(admin["_id"]),
        email=admin["email"],
        name=admin.get("name", "Administrator"),
        last_login_at=admin.get("last_login_at"),
    )


@router.post("/login", response_model=AdminOut)
def login(payload: LoginIn, request: Request, response: Response):
    rate_limit(request, "login", settings.login_rate_limit, settings.login_rate_window)
    admin = admin_users().find_one({"email": str(payload.email).lower()})
    # Constant-ish work whether or not the account exists.
    stored_hash = admin["password_hash"] if admin else hash_password("placeholder-password-1")
    ok = verify_password(payload.password, stored_hash)
    if not admin or not ok or not admin.get("is_active", True):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password.")
    token, exp = create_token(admin)
    admin_users().update_one({"_id": admin["_id"]}, {"$set": {"last_login_at": utcnow()}})
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        httponly=True,
        secure=settings.cookie_secure or settings.is_production,
        samesite="lax",
        path="/",
        max_age=settings.session_hours * 3600,
    )
    return _serialize(admin)


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(settings.cookie_name, path="/")
    return {"ok": True}


@router.get("/me", response_model=AdminOut)
def me(admin: AdminDep):
    return _serialize(admin)


@router.post("/password", status_code=200)
def change_password(payload: PasswordChangeIn, admin: AdminDep, response: Response):
    if not verify_password(payload.current_password, admin["password_hash"]):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect.")
    if payload.current_password == payload.new_password:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Choose a different password.")
    admin_users().update_one(
        {"_id": admin["_id"]},
        {
            "$set": {
                "password_hash": hash_password(payload.new_password),
                "password_changed_at": utcnow(),
            },
            "$inc": {"token_version": 1},
        },
    )
    # Old sessions are now invalid because token_version changed.
    response.delete_cookie(settings.cookie_name, path="/")
    return {"ok": True, "message": "Password changed. Please sign in again."}
