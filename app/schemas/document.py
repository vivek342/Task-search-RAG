"""Document Pydantic schemas."""

import uuid
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

from app.models.document import DocumentStatus


class DocumentCreate(BaseModel):
    """Request body for creating a document."""
    title: str = Field(..., min_length=1, max_length=500, description="Document title")
    content: str = Field(..., min_length=1, description="Document content / body text")
    category_id: uuid.UUID | None = Field(None, description="Optional category UUID")
    tag_ids: List[uuid.UUID] = Field(default_factory=list, description="List of tag UUIDs to attach")


class DocumentUpdate(BaseModel):
    """Request body for updating a document."""
    title: str | None = Field(None, min_length=1, max_length=500)
    content: str | None = Field(None, min_length=1)
    category_id: uuid.UUID | None = None
    tag_ids: List[uuid.UUID] | None = None


class DocumentRead(BaseModel):
    """Response representation of a document."""
    id: uuid.UUID
    tenant_id: uuid.UUID
    title: str
    content: str
    category_id: uuid.UUID | None
    status: DocumentStatus
    created_at: datetime
    updated_at: datetime
    tags: List["TagBrief"] = []

    model_config = {"from_attributes": True}


class TagBrief(BaseModel):
    """Minimal tag info embedded inside a document response."""
    id: uuid.UUID
    name: str

    model_config = {"from_attributes": True}


# Rebuild so forward ref "TagBrief" resolves
DocumentRead.model_rebuild()
