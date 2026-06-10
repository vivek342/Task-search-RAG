"""Standard API response helpers."""

from typing import Any, Optional


def success_response(
    data: Any,
    meta: Optional[dict] = None,
) -> dict:
    """Wrap data in the standard success envelope."""
    response = {"success": True, "data": data}
    if meta is not None:
        response["meta"] = meta
    return response


def paginated_response(
    data: Any,
    page: int,
    limit: int,
    total: int,
) -> dict:
    """Wrap paginated data in the standard envelope with meta."""
    return {
        "success": True,
        "data": data,
        "meta": {
            "page": page,
            "limit": limit,
            "total": total,
        },
    }


def error_response(detail: str) -> dict:
    """Wrap an error message in the standard envelope."""
    return {"success": False, "detail": detail}
