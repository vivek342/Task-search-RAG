"""Document CRUD endpoints."""

import uuid

from fastapi import APIRouter, HTTPException, Query

from app.core.dependencies import DbSession, TenantId
from app.core.responses import paginated_response, success_response
from app.models.document import DocumentStatus
from app.models.job import Job
from app.schemas.document import DocumentCreate, DocumentRead, DocumentUpdate
from app.services.document_service import document_service
from app.services.rule_engine import execute_rules_for_document
from app.workers.tasks import process_document_embedding

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post(
    "",
    response_model=None,
    status_code=201,
    summary="Create a document",
    description=(
        "Create a new document with status='pending'. "
        "Evaluates all enabled rules for the tenant. "
        "Queues a Celery task for embedding generation."
    ),
)
async def create_document(
    body: DocumentCreate,
    tenant_id: TenantId,
    db: DbSession,
):
    # 1. Save document with status=pending
    data = body.model_dump(exclude={"tag_ids"})
    doc = await document_service.create_with_tags(db, tenant_id, data, body.tag_ids)

    # 2. Execute rule engine
    doc_data = {"title": doc.title, "content": doc.content}
    await execute_rules_for_document(db, tenant_id, doc.id, doc_data)

    # 3. Create Job record
    job = Job(document_id=doc.id)
    db.add(job)
    await db.commit()
    doc = await document_service.get(db, tenant_id, doc.id)
    await db.refresh(job)

    # 4. Queue Celery task
    process_document_embedding.delay(str(doc.id), str(job.id))

    result = DocumentRead.model_validate(doc).model_dump(mode="json")
    result["job_id"] = str(job.id)
    return success_response(result)


@router.get(
    "",
    response_model=None,
    summary="List documents",
    description="List documents with pagination, sorting, and filters (status, category_id).",
)
async def list_documents(
    tenant_id: TenantId,
    db: DbSession,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    sort: str | None = Query(None, description="Sort field (e.g. created_at, -created_at)"),
    status: DocumentStatus | None = Query(None, description="Filter by processing status"),
    category_id: uuid.UUID | None = Query(None, description="Filter by category UUID"),
):
    filters = {}
    if status is not None:
        filters["status"] = status
    if category_id is not None:
        filters["category_id"] = category_id

    items, total = await document_service.list(
        db, tenant_id, page=page, limit=limit, sort=sort, filters=filters
    )
    data = [DocumentRead.model_validate(i).model_dump(mode="json") for i in items]
    return paginated_response(data, page, limit, total)


@router.get(
    "/{document_id}",
    response_model=None,
    summary="Get document by ID",
    description="Retrieve a single document by its UUID.",
)
async def get_document(
    document_id: uuid.UUID,
    tenant_id: TenantId,
    db: DbSession,
):
    doc = await document_service.get(db, tenant_id, document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return success_response(DocumentRead.model_validate(doc).model_dump(mode="json"))


@router.put(
    "/{document_id}",
    response_model=None,
    summary="Update a document",
    description="Update an existing document by its UUID.",
)
async def update_document(
    document_id: uuid.UUID,
    body: DocumentUpdate,
    tenant_id: TenantId,
    db: DbSession,
):
    data = body.model_dump(exclude={"tag_ids"}, exclude_unset=True)
    doc = await document_service.update_with_tags(
        db, tenant_id, document_id, data, body.tag_ids
    )
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return success_response(DocumentRead.model_validate(doc).model_dump(mode="json"))


@router.delete(
    "/{document_id}",
    response_model=None,
    summary="Delete a document",
    description="Delete a document by its UUID.",
)
async def delete_document(
    document_id: uuid.UUID,
    tenant_id: TenantId,
    db: DbSession,
):
    deleted = await document_service.delete(db, tenant_id, document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found")
    return success_response({"deleted": True})
