"""Typed JSON tool dispatch fixture for R04-T035.

Implements a monolithic baseline (`dispatch_tool_baseline`) and a refactored
version (`dispatch_tool`) that extracts `validate_tool_request` as a named
responsibility while preserving the exact contract.

This is a local contract fixture, not a full MCP transport implementation.
"""

from __future__ import annotations

import json
from typing import Any, Callable


def _add(a: int | float, b: int | float) -> int | float:
    return a + b


def _multiply(a: int | float, b: int | float) -> int | float:
    return a * b


ALLOWED_TOOLS: dict[str, Callable[[int | float, int | float], int | float]] = {
    "add": _add,
    "multiply": _multiply,
}


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _error_envelope(tool: Any, code: str, message: str) -> dict[str, Any]:
    return {
        "ok": False,
        "tool": tool if isinstance(tool, str) else None,
        "error": {"code": code, "message": message},
        "simulation_mode": True,
    }


def dispatch_tool_baseline(
    payload_json: str,
    execution_log: list[str] | None = None,
) -> dict[str, Any]:
    """Monolithic baseline: parses JSON, validates allowlist/args, and executes."""
    try:
        payload = json.loads(payload_json)
    except json.JSONDecodeError as exc:
        return _error_envelope(None, "INVALID_JSON", f"Invalid JSON: {exc.msg}")

    if not isinstance(payload, dict):
        return _error_envelope(None, "INVALID_REQUEST", "Request payload must be a JSON object")

    tool = payload.get("tool")
    if not isinstance(tool, str) or tool not in ALLOWED_TOOLS:
        return _error_envelope(tool, "UNKNOWN_TOOL", f"Tool '{tool}' is not in the allowlist")

    args = payload.get("args")
    if not isinstance(args, dict):
        return _error_envelope(tool, "INVALID_ARGS", "'args' must be a JSON object")

    if "a" not in args or "b" not in args:
        return _error_envelope(tool, "MISSING_ARG", "Arguments 'a' and 'b' are required")

    a, b = args["a"], args["b"]
    if not _is_number(a) or not _is_number(b):
        return _error_envelope(tool, "INVALID_ARG_TYPE", "Arguments 'a' and 'b' must be numbers")

    if execution_log is not None:
        execution_log.append(tool)
    result = ALLOWED_TOOLS[tool](a, b)
    return {
        "ok": True,
        "tool": tool,
        "result": result,
        "simulation_mode": True,
    }


def validate_tool_request(
    payload_json: str,
) -> tuple[str, int | float, int | float]:
    """Extracted responsibility: validate JSON request, allowlist, and numeric args.

    Raises:
        ToolValidationError: With structured error metadata if validation fails.
    """
    try:
        payload = json.loads(payload_json)
    except json.JSONDecodeError as exc:
        raise ToolValidationError(None, "INVALID_JSON", f"Invalid JSON: {exc.msg}") from exc

    if not isinstance(payload, dict):
        raise ToolValidationError(None, "INVALID_REQUEST", "Request payload must be a JSON object")

    tool = payload.get("tool")
    if not isinstance(tool, str) or tool not in ALLOWED_TOOLS:
        raise ToolValidationError(tool, "UNKNOWN_TOOL", f"Tool '{tool}' is not in the allowlist")

    args = payload.get("args")
    if not isinstance(args, dict):
        raise ToolValidationError(tool, "INVALID_ARGS", "'args' must be a JSON object")

    if "a" not in args or "b" not in args:
        raise ToolValidationError(tool, "MISSING_ARG", "Arguments 'a' and 'b' are required")

    a, b = args["a"], args["b"]
    if not _is_number(a) or not _is_number(b):
        raise ToolValidationError(tool, "INVALID_ARG_TYPE", "Arguments 'a' and 'b' must be numbers")

    return tool, a, b


class ToolValidationError(Exception):
    """Structured validation error raised before any tool executes."""

    def __init__(self, tool: Any, code: str, message: str) -> None:
        super().__init__(message)
        self.tool = tool
        self.code = code
        self.message = message


def dispatch_tool(
    payload_json: str,
    execution_log: list[str] | None = None,
) -> dict[str, Any]:
    """Refactored dispatcher delegating validation to `validate_tool_request`."""
    try:
        tool, a, b = validate_tool_request(payload_json)
    except ToolValidationError as exc:
        return _error_envelope(exc.tool, exc.code, exc.message)

    if execution_log is not None:
        execution_log.append(tool)
    result = ALLOWED_TOOLS[tool](a, b)
    return {
        "ok": True,
        "tool": tool,
        "result": result,
        "simulation_mode": True,
    }


def main() -> None:
    """Run the documented fixture cases."""
    fixture_calls = [
        '{"tool": "add", "args": {"a": 2, "b": 3}}',
        '{"tool": "multiply", "args": {"a": 2, "b": 3}}',
        '{"tool": "divide", "args": {"a": 2, "b": 3}}',
        '{"tool": "add", "args": {"a": "2", "b": 3}}',
    ]
    outputs = [dispatch_tool(call) for call in fixture_calls]
    print(json.dumps(outputs, indent=2))


if __name__ == "__main__":
    main()
