"""Semantic search endpoint — pgvector cosine similarity."""

import uuid

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select, func, text
from pgvector.sqlalchemy import Vector

from app.core.dependencies import DbSession, TenantId
from app.core.responses import paginated_response
from app.models.document import Document
from app.services.embedding_service import generate_embedding

router = APIRouter(prefix="/search", tags=["Search"])


@router.get(
    "",
    response_model=None,
    summary="Semantic search",
    description=(
        "Search documents by semantic similarity using Gemini embeddings "
        "and pgvector cosine distance. Results are filtered by tenant and "
        "ordered by similarity score (highest first)."
    ),
)
async def semantic_search(
    tenant_id: TenantId,
    db: DbSession,
    q: str = Query(..., min_length=1, description="Search query text"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
):
    # 1. Generate embedding for the query
    try:
        query_embedding = generate_embedding(q)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate query embedding: {str(e)}",
        )

    # 2. Cosine similarity search, filtered by tenant
    # pgvector: 1 - (embedding <=> query) = cosine similarity
    cosine_distance = Document.embedding.cosine_distance(query_embedding)
    similarity = (1 - cosine_distance).label("similarity")

    query = (
        select(
            Document.id,
            Document.title,
            Document.content,
            similarity,
        )
        .where(
            Document.tenant_id == tenant_id,
            Document.embedding.isnot(None),
        )
        .order_by(cosine_distance)  # ascending distance = descending similarity
    )

    # Count total matches
    count_q = select(func.count()).select_from(
        select(Document.id)
        .where(
            Document.tenant_id == tenant_id,
            Document.embedding.isnot(None),
        )
        .subquery()
    )
    total = (await db.execute(count_q)).scalar() or 0

    # Paginate
    query = query.offset((page - 1) * limit).limit(limit)
    results = (await db.execute(query)).all()

    data = [
        {
            "id": str(row.id),
            "title": row.title,
            "content": row.content[:200] + "..." if len(row.content) > 200 else row.content,
            "similarity": round(float(row.similarity), 4),
        }
        for row in results
    ]

    return paginated_response(data, page, limit, total)
