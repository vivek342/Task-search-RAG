"""FastAPI application entry point."""

from fastapi import FastAPI

from app.core.config import settings
from app.core.middleware import TenantMiddleware
from app.core.exceptions import register_exception_handlers

# ── Import routers ───────────────────────────────────────────────────────────
from app.api.routes.categories import router as categories_router
from app.api.routes.tags import router as tags_router
from app.api.routes.documents import router as documents_router
from app.api.routes.rules import router as rules_router
from app.api.routes.jobs import router as jobs_router
from app.api.routes.search import router as search_router

app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "A multi-tenant document management platform with rule engine, "
        "async processing, and semantic search powered by pgvector."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── Middleware ────────────────────────────────────────────────────────────────
app.add_middleware(TenantMiddleware)

# ── Exception Handlers ──────────────────────────────────────────────────────
register_exception_handlers(app)

# ── Register Routers ────────────────────────────────────────────────────────
app.include_router(categories_router)
app.include_router(tags_router)
app.include_router(documents_router)
app.include_router(rules_router)
app.include_router(jobs_router)
app.include_router(search_router)


# ── Health Check ─────────────────────────────────────────────────────────────
@app.get("/health", tags=["Health"], summary="Health check")
async def health_check():
    """Return service health status."""
    return {"status": "healthy", "service": settings.APP_NAME}
