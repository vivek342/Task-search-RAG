"""Rule Pydantic schemas."""

import uuid
from datetime import datetime
from typing import Any, List
from pydantic import BaseModel, Field


class RuleCondition(BaseModel):
    """A single condition within a rule."""
    field: str = Field(..., description="Document field to evaluate (e.g. 'title', 'content')")
    operator: str = Field(
        ...,
        description="Comparison operator: equals, contains, greater_than, less_than, in",
    )
    value: Any = Field(..., description="Value to compare against")


class RuleCreate(BaseModel):
    """Request body for creating a rule."""
    name: str = Field(..., min_length=1, max_length=255, description="Rule name")
    conditions: List[RuleCondition] = Field(..., min_length=1, description="List of conditions")
    enabled: bool = Field(True, description="Whether the rule is active")


class RuleUpdate(BaseModel):
    """Request body for updating a rule."""
    name: str | None = Field(None, min_length=1, max_length=255)
    conditions: List[RuleCondition] | None = None
    enabled: bool | None = None


class RuleRead(BaseModel):
    """Response representation of a rule."""
    id: uuid.UUID
    tenant_id: uuid.UUID
    name: str
    conditions: List[RuleCondition]
    enabled: bool
    created_at: datetime

    model_config = {"from_attributes": True}
