"""Tag Pydantic schemas."""

import uuid
from datetime import datetime
from pydantic import BaseModel, Field


class TagCreate(BaseModel):
    """Request body for creating a tag."""
    name: str = Field(..., min_length=1, max_length=255, description="Tag name")


class TagUpdate(BaseModel):
    """Request body for updating a tag."""
    name: str | None = Field(None, min_length=1, max_length=255, description="Tag name")


class TagRead(BaseModel):
    """Response representation of a tag."""
    id: uuid.UUID
    tenant_id: uuid.UUID
    name: str
    created_at: datetime

    model_config = {"from_attributes": True}
