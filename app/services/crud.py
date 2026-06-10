"""Generic tenant-scoped CRUD service for reuse across resources."""

import uuid
from typing import Any, Dict, List, Optional, Sequence, Tuple, Type, TypeVar

from sqlalchemy import Select, func, select, asc, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import Base

ModelT = TypeVar("ModelT", bound=Base)


class TenantCRUDService:
    """
    Reusable CRUD helper that **always** filters by tenant_id.

    Usage:
        svc = TenantCRUDService(Category)
        items, total = await svc.list(db, tenant_id, page=1, limit=20)
    """

    def __init__(self, model: Type[ModelT]):
        self.model = model

    # ── helpers ──────────────────────────────────────────────────────────────
    def _base_query(self, tenant_id: uuid.UUID) -> Select:
        """Return a SELECT filtered by tenant_id."""
        return select(self.model).where(self.model.tenant_id == tenant_id)

    @staticmethod
    def _apply_sort(query: Select, model: Type[ModelT], sort: str | None) -> Select:
        """Apply ordering.  Prefix with '-' for descending."""
        if not sort:
            return query
        if sort.startswith("-"):
            col_name = sort[1:]
            direction = desc
        else:
            col_name = sort
            direction = asc
        column = getattr(model, col_name, None)
        if column is not None:
            query = query.order_by(direction(column))
        return query

    # ── CRUD ─────────────────────────────────────────────────────────────────

    async def list(
        self,
        db: AsyncSession,
        tenant_id: uuid.UUID,
        *,
        page: int = 1,
        limit: int = 20,
        sort: str | None = None,
        filters: Dict[str, Any] | None = None,
    ) -> Tuple[Sequence[ModelT], int]:
        """Return a paginated, sorted, filtered list + total count."""
        query = self._base_query(tenant_id)

        # Dynamic column filters
        if filters:
            for col_name, value in filters.items():
                column = getattr(self.model, col_name, None)
                if column is not None and value is not None:
                    query = query.where(column == value)

        # Count
        count_q = select(func.count()).select_from(query.subquery())
        total = (await db.execute(count_q)).scalar() or 0

        # Sort + paginate
        query = self._apply_sort(query, self.model, sort)
        query = query.offset((page - 1) * limit).limit(limit)

        result = await db.execute(query)
        return result.scalars().all(), total

    async def get(
        self,
        db: AsyncSession,
        tenant_id: uuid.UUID,
        item_id: uuid.UUID,
    ) -> ModelT | None:
        """Get a single item by ID, scoped to tenant."""
        query = self._base_query(tenant_id).where(self.model.id == item_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def create(
        self,
        db: AsyncSession,
        tenant_id: uuid.UUID,
        data: Dict[str, Any],
    ) -> ModelT:
        """Create a new item belonging to the tenant."""
        item = self.model(tenant_id=tenant_id, **data)
        db.add(item)
        await db.flush()
        await db.refresh(item)
        return item

    async def update(
        self,
        db: AsyncSession,
        tenant_id: uuid.UUID,
        item_id: uuid.UUID,
        data: Dict[str, Any],
    ) -> ModelT | None:
        """Update an existing item (tenant-scoped). Returns None if not found."""
        item = await self.get(db, tenant_id, item_id)
        if item is None:
            return None
        for key, value in data.items():
            if value is not None:
                setattr(item, key, value)
        await db.flush()
        await db.refresh(item)
        return item

    async def delete(
        self,
        db: AsyncSession,
        tenant_id: uuid.UUID,
        item_id: uuid.UUID,
    ) -> bool:
        """Delete an item (tenant-scoped). Returns True if deleted."""
        item = await self.get(db, tenant_id, item_id)
        if item is None:
            return False
        await db.delete(item)
        await db.flush()
        return True
