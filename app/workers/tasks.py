"""Celery tasks for async document processing."""

import logging

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.workers.celery_app import celery_app
from app.models.document import Document, DocumentStatus
from app.models.job import Job, JobStatus
from app.services.embedding_service import generate_embedding

logger = logging.getLogger(__name__)

# Sync engine for Celery workers (Celery doesn't support async)
_sync_engine = create_engine(settings.sync_database_url, pool_pre_ping=True)
_SyncSession = sessionmaker(_sync_engine)


@celery_app.task(
    bind=True,
    name="process_document_embedding",
    max_retries=3,
    default_retry_delay=10,
    acks_late=True,
)
def process_document_embedding(self, document_id: str, job_id: str) -> dict:
    """
    Background task: generate embedding for a document.

    1. Set status → processing
    2. Generate embedding via Gemini API
    3. Save embedding to document.embedding (pgvector)
    4. Set status → completed
    5. On failure: retry up to 3 times, then → failed
    """
    with _SyncSession() as db:
        try:
            # Fetch document and job
            doc = db.execute(
                select(Document).where(Document.id == document_id)
            ).scalar_one_or_none()

            job = db.execute(
                select(Job).where(Job.id == job_id)
            ).scalar_one_or_none()

            if doc is None or job is None:
                logger.error(f"Document {document_id} or Job {job_id} not found")
                return {"status": "error", "detail": "Document or job not found"}

            # Set processing status
            doc.status = DocumentStatus.PROCESSING
            job.status = JobStatus.PROCESSING
            db.commit()

            # Generate embedding
            text = f"{doc.title} {doc.content}"
            embedding = generate_embedding(text)

            # Save embedding
            doc.embedding = embedding
            doc.status = DocumentStatus.COMPLETED
            job.status = JobStatus.COMPLETED
            db.commit()

            logger.info(f"Successfully processed document {document_id}")
            return {"status": "completed", "document_id": document_id}

        except Exception as exc:
            db.rollback()

            # Update retry count
            job = db.execute(
                select(Job).where(Job.id == job_id)
            ).scalar_one_or_none()

            if job:
                job.retry_count = (job.retry_count or 0) + 1

                if self.request.retries >= self.max_retries:
                    # Final failure
                    job.status = JobStatus.FAILED
                    doc = db.execute(
                        select(Document).where(Document.id == document_id)
                    ).scalar_one_or_none()
                    if doc:
                        doc.status = DocumentStatus.FAILED
                    db.commit()
                    logger.error(
                        f"Document {document_id} processing failed after "
                        f"{self.max_retries} retries: {exc}"
                    )
                    return {"status": "failed", "detail": str(exc)}
                else:
                    db.commit()

            logger.warning(
                f"Retrying document {document_id} "
                f"(attempt {self.request.retries + 1}): {exc}"
            )
            raise self.retry(exc=exc)
