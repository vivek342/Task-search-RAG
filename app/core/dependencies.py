"""FastAPI dependencies for tenant-scoped database access."""

import uuid
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db


def get_tenant_id(request: Request) -> uuid.UUID:
    """
    Extract tenant_id from request state (set by TenantMiddleware).

    This is a FastAPI dependency — inject it into route handlers via
    ``tenant_id: uuid.UUID = Depends(get_tenant_id)``.
    """
    return request.state.tenant_id


# ── Annotated shortcuts for cleaner route signatures ─────────────────────────
TenantId = Annotated[uuid.UUID, Depends(get_tenant_id)]
DbSession = Annotated[AsyncSession, Depends(get_db)]
