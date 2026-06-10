"""Rule CRUD endpoints."""

import uuid

from fastapi import APIRouter, HTTPException, Query

from app.core.dependencies import DbSession, TenantId
from app.core.responses import paginated_response, success_response
from app.models.rule import Rule
from app.schemas.rule import RuleCreate, RuleRead, RuleUpdate
from app.services.crud import TenantCRUDService

router = APIRouter(prefix="/rules", tags=["Rules"])
rule_svc = TenantCRUDService(Rule)


@router.post(
    "",
    response_model=None,
    status_code=201,
    summary="Create a rule",
    description="Create a new rule with conditions for the current tenant.",
)
async def create_rule(
    body: RuleCreate,
    tenant_id: TenantId,
    db: DbSession,
):
    data = body.model_dump()
    # Convert RuleCondition objects to dicts for JSONB storage
    data["conditions"] = [c.model_dump() for c in body.conditions]
    item = await rule_svc.create(db, tenant_id, data)
    return success_response(RuleRead.model_validate(item).model_dump(mode="json"))


@router.get(
    "",
    response_model=None,
    summary="List rules",
    description="List rules with pagination. Filter by enabled status.",
)
async def list_rules(
    tenant_id: TenantId,
    db: DbSession,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    enabled: bool | None = Query(None, description="Filter by enabled status"),
):
    filters = {}
    if enabled is not None:
        filters["enabled"] = enabled

    items, total = await rule_svc.list(
        db, tenant_id, page=page, limit=limit, filters=filters
    )
    data = [RuleRead.model_validate(i).model_dump(mode="json") for i in items]
    return paginated_response(data, page, limit, total)


@router.get(
    "/{rule_id}",
    response_model=None,
    summary="Get rule by ID",
    description="Retrieve a single rule by its UUID.",
)
async def get_rule(
    rule_id: uuid.UUID,
    tenant_id: TenantId,
    db: DbSession,
):
    item = await rule_svc.get(db, tenant_id, rule_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    return success_response(RuleRead.model_validate(item).model_dump(mode="json"))


@router.put(
    "/{rule_id}",
    response_model=None,
    summary="Update a rule",
    description="Update an existing rule by its UUID.",
)
async def update_rule(
    rule_id: uuid.UUID,
    body: RuleUpdate,
    tenant_id: TenantId,
    db: DbSession,
):
    data = body.model_dump(exclude_unset=True)
    if "conditions" in data and data["conditions"] is not None:
        data["conditions"] = [c.model_dump() for c in body.conditions]
    item = await rule_svc.update(db, tenant_id, rule_id, data)
    if item is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    return success_response(RuleRead.model_validate(item).model_dump(mode="json"))


@router.delete(
    "/{rule_id}",
    response_model=None,
    summary="Delete a rule",
    description="Delete a rule by its UUID.",
)
async def delete_rule(
    rule_id: uuid.UUID,
    tenant_id: TenantId,
    db: DbSession,
):
    deleted = await rule_svc.delete(db, tenant_id, rule_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Rule not found")
    return success_response({"deleted": True})
