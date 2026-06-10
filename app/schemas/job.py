"""Job Pydantic schemas."""

import uuid
from datetime import datetime
from pydantic import BaseModel

from app.models.job import JobStatus


class JobRead(BaseModel):
    """Response representation of a background job."""
    id: uuid.UUID
    document_id: uuid.UUID
    status: JobStatus
    retry_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
