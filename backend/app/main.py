"""SANZIRA Healthcare API — FastAPI application entrypoint."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import BASE_DIR, settings
from .db import ensure_indexes, health
from .routers import admin, auth, public

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("sanzira")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        ensure_indexes()
        log.info("MongoDB connected (db=%s) and indexes ensured", settings.mongo_db)
    except Exception as exc:  # pragma: no cover
        log.error("MongoDB unavailable at start-up: %s", exc)
    yield


app = FastAPI(
    title="SANZIRA Healthcare API",
    version="1.0.0",
    description="Product catalogue, single-admin dashboard and automatic product SEO.",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(public.router)
app.include_router(auth.router)
app.include_router(admin.router)

def _media_is_safe(path) -> bool:
    """Refuse to publish a directory that holds application source or secrets.

    Guards against the classic misconfiguration where MEDIA_ROOT is unset or set
    to the project folder, which would serve .env, app/ and the source tree.
    """
    resolved = path.resolve()
    for forbidden in (Path("/"), Path.cwd().resolve(), BASE_DIR):
        if resolved == forbidden:
            return False
    return not any(
        (resolved / name).exists() for name in (".env", "app", "requirements.txt", "scripts", "tests")
    )


def _ensure_media_dir(path: Path) -> bool:
    """Create the media directory, never raising.

    On Vercel the deployment bundle is read-only, so a stray MEDIA_ROOT under it
    raises OSError(E30) and used to abort import of the whole application,
    taking every /api route down with it. A missing media folder must never
    stop the API from booting.
    """
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        log.error("Media directory %s is not writable (%s); no local media will be served.", path, exc)
        return False
    return True


def setup_media(app: FastAPI) -> bool:
    """Mount MEDIA_URL on the upload folder when it is safe and usable."""
    if not _media_is_safe(settings.media_root):
        log.error(
            "Refusing to serve MEDIA_ROOT=%s: it is the project folder or contains application "
            "files. Point MEDIA_ROOT at a dedicated upload directory.",
            settings.media_root,
        )
        return False
    if not _ensure_media_dir(settings.media_root):
        return False
    app.mount(settings.media_url, StaticFiles(directory=str(settings.media_root)), name="media")
    return True


MEDIA_MOUNTED = setup_media(app)


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    """Return field-level messages the admin UI can show inline."""
    fields: dict[str, str] = {}
    for err in exc.errors():
        loc = [str(p) for p in err.get("loc", []) if p not in ("body", "query", "path")]
        fields[".".join(loc) or "form"] = err.get("msg", "Invalid value")
    return JSONResponse(
        status_code=422,
        content={"detail": "Please check the highlighted fields.", "fields": fields},
    )


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):  # pragma: no cover
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


@app.get("/", tags=["meta"])
def root():
    return {
        "name": "SANZIRA Healthcare API",
        "docs": "/docs",
        "health": "/api/health",
        "database": health(),
    }
