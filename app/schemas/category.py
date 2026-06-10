"""Category Pydantic schemas."""

import uuid
from datetime import datetime
from pydantic import BaseModel, Field


class CategoryCreate(BaseModel):
    """Request body for creating a category."""
    name: str = Field(..., min_length=1, max_length=255, description="Category name")


class CategoryUpdate(BaseModel):
    """Request body for updating a category."""
    name: str | None = Field(None, min_length=1, max_length=255, description="Category name")


class CategoryRead(BaseModel):
    """Response representation of a category."""
    id: uuid.UUID
    tenant_id: uuid.UUID
    name: str
    created_at: datetime

    model_config = {"from_attributes": True}
