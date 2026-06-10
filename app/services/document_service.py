"""Document service — extends generic CRUD with tag handling."""

import uuid
from typing import Any, Dict, List, Sequence, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.document import Document
from app.models.tag import Tag
from app.services.crud import TenantCRUDService


class DocumentService(TenantCRUDService):
    """Document-specific CRUD with tag M2M management."""

    def __init__(self):
        super().__init__(Document)

    async def list(
        self,
        db: AsyncSession,
        tenant_id: uuid.UUID,
        *,
        page: int = 1,
        limit: int = 20,
        sort: str | None = None,
        filters: Dict[str, Any] | None = None,
    ) -> Tuple[Sequence[Document], int]:
        """List documents with eager-loaded tags."""
        query = self._base_query(tenant_id).options(selectinload(Document.tags))

        if filters:
            for col_name, value in filters.items():
                column = getattr(self.model, col_name, None)
                if column is not None and value is not None:
                    query = query.where(column == value)

        count_q = select(func.count()).select_from(query.subquery())
        total = (await db.execute(count_q)).scalar() or 0

        query = self._apply_sort(query, self.model, sort)
        query = query.offset((page - 1) * limit).limit(limit)

        result = await db.execute(query)
        return result.scalars().unique().all(), total

    async def get(
        self,
        db: AsyncSession,
        tenant_id: uuid.UUID,
        item_id: uuid.UUID,
    ) -> Document | None:
        """Get a single document with eager-loaded tags."""
        query = (
            self._base_query(tenant_id)
            .where(Document.id == item_id)
            .options(selectinload(Document.tags))
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def create_with_tags(
        self,
        db: AsyncSession,
        tenant_id: uuid.UUID,
        data: Dict[str, Any],
        tag_ids: List[uuid.UUID],
    ) -> Document:
        """Create a document and attach tags."""
        doc = Document(tenant_id=tenant_id, **data)
        db.add(doc)
        await db.flush()

        if tag_ids:
            result = await db.execute(
                select(Tag).where(Tag.id.in_(tag_ids), Tag.tenant_id == tenant_id)
            )
            tags = result.scalars().all()
            doc.tags = list(tags)
            await db.flush()

        await db.refresh(doc)
        # Eager-load tags for response
        return await self.get(db, tenant_id, doc.id)  # type: ignore[return-value]

    async def update_with_tags(
        self,
        db: AsyncSession,
        tenant_id: uuid.UUID,
        item_id: uuid.UUID,
        data: Dict[str, Any],
        tag_ids: List[uuid.UUID] | None = None,
    ) -> Document | None:
        """Update document fields and optionally replace tags."""
        doc = await self.get(db, tenant_id, item_id)
        if doc is None:
            return None

        for key, value in data.items():
            if value is not None:
                setattr(doc, key, value)

        if tag_ids is not None:
            result = await db.execute(
                select(Tag).where(Tag.id.in_(tag_ids), Tag.tenant_id == tenant_id)
            )
            doc.tags = list(result.scalars().all())

        await db.flush()
        await db.refresh(doc)
        return await self.get(db, tenant_id, doc.id)  # type: ignore[return-value]


document_service = DocumentService()
