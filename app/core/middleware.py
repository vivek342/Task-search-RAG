"""Tenant isolation middleware — extracts and validates X-Tenant-ID header."""

import uuid

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from sqlalchemy import select

from app.core.database import async_session_factory
from app.models.tenant import Tenant

# Paths that do NOT require tenant header (health check, docs, etc.)
EXCLUDED_PATHS = {
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
}


class TenantMiddleware(BaseHTTPMiddleware):
    """
    Reads ``X-Tenant-ID`` from every request header, validates that the
    tenant exists in the database, and injects ``request.state.tenant_id``
    for downstream route handlers.

    Returns **403** if the header is missing or the tenant is not found.
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Skip tenant check for excluded paths
        if request.url.path in EXCLUDED_PATHS:
            return await call_next(request)

        # ── Extract header ───────────────────────────────────────────────────
        tenant_header = request.headers.get("X-Tenant-ID")
        if not tenant_header:
            return Response(
                content='{"success":false,"detail":"X-Tenant-ID header is required"}',
                status_code=403,
                media_type="application/json",
            )

        # ── Validate UUID format ─────────────────────────────────────────────
        try:
            tenant_id = uuid.UUID(tenant_header)
        except ValueError:
            return Response(
                content='{"success":false,"detail":"X-Tenant-ID must be a valid UUID"}',
                status_code=403,
                media_type="application/json",
            )

        # ── Check tenant exists ──────────────────────────────────────────────
        async with async_session_factory() as session:
            result = await session.execute(
                select(Tenant.id).where(Tenant.id == tenant_id)
            )
            if result.scalar_one_or_none() is None:
                return Response(
                    content='{"success":false,"detail":"Tenant not found"}',
                    status_code=403,
                    media_type="application/json",
                )

        # ── Inject into request state ────────────────────────────────────────
        request.state.tenant_id = tenant_id
        return await call_next(request)
