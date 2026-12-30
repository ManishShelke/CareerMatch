"""CareerMatch AI FastAPI Application Entrypoint."""

from __future__ import annotations

import asyncio
import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import auth, career, dashboard, jobs, matches, resumes, saved_jobs
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.rate_limit import enforce_rate_limit
from app.database.init_db import init_db
from app.database.session import check_pgvector_available, get_session_factory
from app.services.job_discovery.service import discover_jobs, update_job_freshness

logger = logging.getLogger(__name__)
settings = get_settings()
configure_logging(debug=settings.debug)


async def _background_refresh_loop():
    """Optional periodic background job refresh when ENABLE_BACKGROUND_REFRESH=true."""
    interval_seconds = max(3600, settings.job_refresh_interval_hours * 3600)
    while True:
        await asyncio.sleep(interval_seconds)
        try:
            db = get_session_factory()()
            try:
                await discover_jobs(db, use_default_sources=True, max_jobs_per_source=40)
                update_job_freshness(db)
            finally:
                db.close()
        except Exception as exc:
            logger.warning("Background job refresh error: %s", exc)


_init_lock = threading.Lock()
_initialized = False


def _ensure_initialized() -> None:
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if _initialized:
            return
        init_db()
        settings.upload_path.mkdir(parents=True, exist_ok=True)
        _initialized = True


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _ensure_initialized()
    bg_task = None
    if settings.enable_background_refresh:
        bg_task = asyncio.create_task(_background_refresh_loop())
        logger.info("Background job refresh task started.")
    yield
    if bg_task:
        bg_task.cancel()


app = FastAPI(
    title="CareerMatch AI API",
    description=(
        "AI-powered Resume Screening, Live Job Discovery, Explainable Compatibility Matching, "
        "and Career Roadmap API."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    _ensure_initialized()
    # Global lightweight rate limit (skip health checks)
    if request.url.path != "/api/health" and request.method != "OPTIONS":
        try:
            enforce_rate_limit(
                request,
                scope="global",
                limit=settings.rate_limit_requests_per_minute,
            )
        except HTTPException as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"detail": exc.detail},
                headers=exc.headers or {},
            )

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if not settings.debug:
        response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    errors = []
    for err in exc.errors():
        loc = ".".join(str(x) for x in err.get("loc", []) if x != "body")
        errors.append(f"{loc}: {err.get('msg')}" if loc else err.get("msg"))
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": "; ".join(errors) or "Invalid request payload."},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled server exception: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected server error occurred. Please try again."},
    )


# Mount all routers under /api
app.include_router(auth.router, prefix="/api")
app.include_router(resumes.router, prefix="/api")
app.include_router(jobs.router, prefix="/api")
app.include_router(matches.router, prefix="/api")
app.include_router(career.router, prefix="/api")
app.include_router(saved_jobs.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.app_env,
        "database_dialect": "postgresql" if settings.database_url.startswith("postgres") else "sqlite",
        "pgvector_available": check_pgvector_available(),
        "llm_configured": settings.is_llm_configured,
        "search_configured": settings.is_search_configured,
        "playwright_enabled": settings.playwright_enabled,
    }
