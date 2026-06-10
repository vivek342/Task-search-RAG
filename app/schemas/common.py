"""Shared Pydantic schemas used across multiple resources."""

from typing import Any, Generic, List, Optional, TypeVar
from pydantic import BaseModel

T = TypeVar("T")


class PaginationMeta(BaseModel):
    """Pagination metadata included in list responses."""
    page: int
    limit: int
    total: int


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard paginated response envelope."""
    success: bool = True
    data: List[T]
    meta: PaginationMeta


class SingleResponse(BaseModel, Generic[T]):
    """Standard single-item response envelope."""
    success: bool = True
    data: T


class ErrorResponse(BaseModel):
    """Standard error response envelope."""
    success: bool = False
    detail: str
