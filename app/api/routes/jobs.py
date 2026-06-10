"""Job status endpoint."""

import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.core.dependencies import DbSession, TenantId
from app.core.responses import success_response
from app.models.job import Job
from app.models.document import Document
from app.schemas.job import JobRead

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get(
    "/{job_id}",
    response_model=None,
    summary="Get job status",
    description="Retrieve the status of a background processing job.",
)
async def get_job(
    job_id: uuid.UUID,
    tenant_id: TenantId,
    db: DbSession,
):
    # Join through document to enforce tenant isolation
    result = await db.execute(
        select(Job)
        .join(Document, Job.document_id == Document.id)
        .where(Job.id == job_id, Document.tenant_id == tenant_id)
    )
    job = result.scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return success_response(JobRead.model_validate(job).model_dump(mode="json"))
