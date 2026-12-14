from __future__ import annotations

import json
from typing import Any

from app.tools import implementations
from app.tools.schemas import TOOL_SCHEMAS

TOOL_FUNCS = {
    "get_order_status": implementations.get_order_status,
    "get_customer": implementations.get_customer,
    "calculate_discount": implementations.calculate_discount,
}


def execute_tool(name: str, arguments: str | dict | None) -> dict:
    """Always returns a dict. Errors are results, never exceptions."""
    func = TOOL_FUNCS.get(name)
    if func is None:
        return {"error": f"unknown tool '{name}'"}

    if isinstance(arguments, str):
        try:
            parsed: Any = json.loads(arguments) if arguments.strip() else {}
        except json.JSONDecodeError as exc:
            return {"error": f"invalid arguments JSON: {exc}"}
    else:
        parsed = arguments or {}

    if not isinstance(parsed, dict):
        return {"error": "invalid arguments: expected a JSON object"}

    try:
        return func(**parsed)
    except TypeError as exc:  # wrong/missing kwargs
        return {"error": f"invalid argument: {exc}"}
    except Exception as exc:  # noqa: BLE001 - defensive
        return {"error": f"{type(exc).__name__}: {exc}"}