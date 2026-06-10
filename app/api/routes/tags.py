"""Tag CRUD endpoints."""

import uuid

from fastapi import APIRouter, HTTPException, Query

from app.core.dependencies import DbSession, TenantId
from app.core.responses import paginated_response, success_response
from app.models.tag import Tag
from app.schemas.tag import TagCreate, TagRead, TagUpdate
from app.services.crud import TenantCRUDService

router = APIRouter(prefix="/tags", tags=["Tags"])
tag_svc = TenantCRUDService(Tag)


@router.post(
    "",
    response_model=None,
    status_code=201,
    summary="Create a tag",
    description="Create a new tag for the current tenant.",
)
async def create_tag(
    body: TagCreate,
    tenant_id: TenantId,
    db: DbSession,
):
    item = await tag_svc.create(db, tenant_id, body.model_dump())
    return success_response(TagRead.model_validate(item).model_dump(mode="json"))


@router.get(
    "",
    response_model=None,
    summary="List tags",
    description="List tags with pagination.",
)
async def list_tags(
    tenant_id: TenantId,
    db: DbSession,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    sort: str | None = Query(None),
):
    items, total = await tag_svc.list(db, tenant_id, page=page, limit=limit, sort=sort)
    data = [TagRead.model_validate(i).model_dump(mode="json") for i in items]
    return paginated_response(data, page, limit, total)


@router.get(
    "/{tag_id}",
    response_model=None,
    summary="Get tag by ID",
    description="Retrieve a single tag by its UUID.",
)
async def get_tag(
    tag_id: uuid.UUID,
    tenant_id: TenantId,
    db: DbSession,
):
    item = await tag_svc.get(db, tenant_id, tag_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Tag not found")
    return success_response(TagRead.model_validate(item).model_dump(mode="json"))


@router.put(
    "/{tag_id}",
    response_model=None,
    summary="Update a tag",
    description="Update an existing tag by its UUID.",
)
async def update_tag(
    tag_id: uuid.UUID,
    body: TagUpdate,
    tenant_id: TenantId,
    db: DbSession,
):
    item = await tag_svc.update(db, tenant_id, tag_id, body.model_dump(exclude_unset=True))
    if item is None:
        raise HTTPException(status_code=404, detail="Tag not found")
    return success_response(TagRead.model_validate(item).model_dump(mode="json"))


@router.delete(
    "/{tag_id}",
    response_model=None,
    summary="Delete a tag",
    description="Delete a tag by its UUID.",
)
async def delete_tag(
    tag_id: uuid.UUID,
    tenant_id: TenantId,
    db: DbSession,
):
    deleted = await tag_svc.delete(db, tenant_id, tag_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Tag not found")
    return success_response({"deleted": True})
