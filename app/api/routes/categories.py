"""Category CRUD endpoints."""

import uuid

from fastapi import APIRouter, HTTPException, Query

from app.core.dependencies import DbSession, TenantId
from app.core.responses import paginated_response, success_response
from app.models.category import Category
from app.schemas.category import CategoryCreate, CategoryRead, CategoryUpdate
from app.services.crud import TenantCRUDService

router = APIRouter(prefix="/categories", tags=["Categories"])
category_svc = TenantCRUDService(Category)


@router.post(
    "",
    response_model=None,
    status_code=201,
    summary="Create a category",
    description="Create a new category for the current tenant.",
)
async def create_category(
    body: CategoryCreate,
    tenant_id: TenantId,
    db: DbSession,
):
    item = await category_svc.create(db, tenant_id, body.model_dump())
    return success_response(CategoryRead.model_validate(item).model_dump(mode="json"))


@router.get(
    "",
    response_model=None,
    summary="List categories",
    description="List categories with pagination and sorting.",
)
async def list_categories(
    tenant_id: TenantId,
    db: DbSession,
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    sort: str | None = Query(None, description="Sort field (prefix with - for desc)"),
):
    items, total = await category_svc.list(db, tenant_id, page=page, limit=limit, sort=sort)
    data = [CategoryRead.model_validate(i).model_dump(mode="json") for i in items]
    return paginated_response(data, page, limit, total)


@router.get(
    "/{category_id}",
    response_model=None,
    summary="Get category by ID",
    description="Retrieve a single category by its UUID.",
)
async def get_category(
    category_id: uuid.UUID,
    tenant_id: TenantId,
    db: DbSession,
):
    item = await category_svc.get(db, tenant_id, category_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Category not found")
    return success_response(CategoryRead.model_validate(item).model_dump(mode="json"))


@router.put(
    "/{category_id}",
    response_model=None,
    summary="Update a category",
    description="Update an existing category by its UUID.",
)
async def update_category(
    category_id: uuid.UUID,
    body: CategoryUpdate,
    tenant_id: TenantId,
    db: DbSession,
):
    item = await category_svc.update(
        db, tenant_id, category_id, body.model_dump(exclude_unset=True)
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Category not found")
    return success_response(CategoryRead.model_validate(item).model_dump(mode="json"))


@router.delete(
    "/{category_id}",
    response_model=None,
    summary="Delete a category",
    description="Delete a category by its UUID.",
)
async def delete_category(
    category_id: uuid.UUID,
    tenant_id: TenantId,
    db: DbSession,
):
    deleted = await category_svc.delete(db, tenant_id, category_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Category not found")
    return success_response({"deleted": True})
