"""Rule engine — evaluates rule conditions against documents."""

import uuid
from datetime import datetime, timezone
from typing import Any, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.rule import Rule
from app.models.rule_execution import RuleExecution


def evaluate_condition(document_data: dict, condition: dict) -> bool:
    """
    Evaluate a single condition against document fields.

    Supported operators: equals, contains, greater_than, less_than, in
    """
    field = condition.get("field", "")
    operator = condition.get("operator", "")
    value = condition.get("value")

    doc_value = document_data.get(field)
    if doc_value is None:
        return False

    try:
        if operator == "equals":
            return str(doc_value).lower() == str(value).lower()

        elif operator == "contains":
            return str(value).lower() in str(doc_value).lower()

        elif operator == "greater_than":
            return float(doc_value) > float(value)

        elif operator == "less_than":
            return float(doc_value) < float(value)

        elif operator == "in":
            if isinstance(value, list):
                return str(doc_value).lower() in [str(v).lower() for v in value]
            return str(doc_value).lower() in str(value).lower()

        else:
            return False
    except (ValueError, TypeError):
        return False


def evaluate_rule(document_data: dict, conditions: list) -> bool:
    """
    Evaluate ALL conditions for a rule (AND logic).
    Returns True only if every condition matches.
    """
    return all(evaluate_condition(document_data, c) for c in conditions)


async def execute_rules_for_document(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    document_id: uuid.UUID,
    document_data: dict,
) -> List[RuleExecution]:
    """
    Fetch all enabled rules for the tenant, evaluate each against the
    document, and save RuleExecution records.
    """
    # Fetch enabled rules for this tenant
    result = await db.execute(
        select(Rule).where(Rule.tenant_id == tenant_id, Rule.enabled == True)
    )
    rules = result.scalars().all()

    executions = []
    for rule in rules:
        matched = evaluate_rule(document_data, rule.conditions)
        execution = RuleExecution(
            document_id=document_id,
            rule_id=rule.id,
            matched=matched,
            executed_at=datetime.now(timezone.utc),
        )
        db.add(execution)
        executions.append(execution)

    await db.flush()
    return executions
