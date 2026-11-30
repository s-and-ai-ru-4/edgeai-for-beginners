#!/usr/bin/env python3
"""Local JSON tool-dispatch contract fixture for Module 08 (Models as Tools).

Scope and simulation boundary:
- This module is a deterministic, in-process local contract fixture using only
  the Python standard library.
- It demonstrates tool naming via an explicit allowlist, strict JSON and
  numeric argument validation, dispatch isolation (a failed call cannot execute
  any tool), and structured error envelopes.
- It is NOT a full Model Context Protocol (MCP) transport implementation (no
  JSON-RPC 2.0 framing, stdio/SSE/HTTP transport, capability negotiation, or
  session lifecycle) and does NOT invoke Foundry Local, Azure AI Foundry, any
  LLM/SLM, GPU/NPU hardware, or external network service.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple, Union

Number = Union[int, float]
ToolHandler = Callable[[Number, Number], Number]

ALLOWLIST_TOOLS: Tuple[str, ...] = ("add", "multiply")
REQUIRED_TOP_LEVEL_KEYS = frozenset({"tool", "arguments"})
REQUIRED_ARGUMENT_KEYS = frozenset({"a", "b"})

ERROR_INVALID_JSON = "INVALID_JSON"
ERROR_INVALID_REQUEST = "INVALID_REQUEST"
ERROR_UNKNOWN_TOOL = "UNKNOWN_TOOL"
ERROR_INVALID_ARGUMENTS = "INVALID_ARGUMENTS"
ERROR_NUMERIC_OVERFLOW = "NUMERIC_OVERFLOW"


def add_numbers(a: Number, b: Number) -> Number:
    """Return the sum of two validated finite numbers."""
    return a + b


def multiply_numbers(a: Number, b: Number) -> Number:
    """Return the product of two validated finite numbers."""
    return a * b


DEFAULT_ALLOWLIST: Mapping[str, ToolHandler] = {
    "add": add_numbers,
    "multiply": multiply_numbers,
}


def _reject_json_constant(constant: str) -> Any:
    """Reject non-standard JSON constants (NaN, Infinity, -Infinity)."""
    raise ValueError(f"Non-standard JSON numeric constant is not allowed: {constant}")


def _is_valid_number(value: Any) -> bool:
    """Return True iff value is a finite int or float, excluding bool.

    Exact boundary decision:
    - Accepts `int` and finite `float` (including 0, negative values, decimals).
    - Rejects `bool` (`True`/`False`) even though `bool` subclasses `int` in Python.
    - Rejects strings (no implicit coercion such as "2" -> 2), None, containers,
      and non-finite floats (`NaN`, `Infinity`, `-Infinity`).
    """
    if isinstance(value, bool):
        return False
    if not isinstance(value, (int, float)):
        return False
    return math.isfinite(value)


def _success_envelope(tool: str, result: Number) -> Dict[str, Any]:
    return {
        "ok": True,
        "tool": tool,
        "result": result,
        "error": None,
    }


def _error_envelope(
    code: str,
    message: str,
    *,
    tool: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    return {
        "ok": False,
        "tool": tool,
        "result": None,
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
        },
    }


class LocalToolDispatcher:
    """Dispatches local JSON tool calls through an explicit allowlist.

    All schema, allowlist, and argument validations execute strictly before
    handler lookup and invocation so a failed call never executes any tool.
    """

    def __init__(self, allowlist: Optional[Mapping[str, ToolHandler]] = None) -> None:
        source = DEFAULT_ALLOWLIST if allowlist is None else allowlist
        self._allowlist: Dict[str, ToolHandler] = dict(source)
        self.execution_log: List[Dict[str, Any]] = []

    @property
    def allowed_tools(self) -> Tuple[str, ...]:
        return tuple(self._allowlist.keys())

    def dispatch_json(self, raw_json: str) -> Dict[str, Any]:
        """Parse a strict JSON tool call string and dispatch it safely."""
        if not isinstance(raw_json, str):
            return _error_envelope(
                ERROR_INVALID_JSON,
                "Raw request must be a JSON string.",
                details={"received_type": type(raw_json).__name__},
            )

        try:
            payload = json.loads(raw_json, parse_constant=_reject_json_constant)
        except (json.JSONDecodeError, ValueError) as exc:
            return _error_envelope(
                ERROR_INVALID_JSON,
                f"Malformed or non-standard JSON payload: {exc}",
            )

        return self.dispatch_call(payload)

    def dispatch_call(self, payload: Any) -> Dict[str, Any]:
        """Validate a decoded JSON call object and invoke at most one allowed tool."""
        if not isinstance(payload, dict):
            return _error_envelope(
                ERROR_INVALID_REQUEST,
                "Request payload must be a JSON object with keys 'tool' and 'arguments'.",
                details={"received_type": type(payload).__name__},
            )

        payload_keys = set(payload.keys())
        missing_top = sorted(REQUIRED_TOP_LEVEL_KEYS - payload_keys)
        extra_top = sorted(payload_keys - REQUIRED_TOP_LEVEL_KEYS)
        if missing_top or extra_top:
            raw_tool = payload.get("tool")
            tool_label = raw_tool if isinstance(raw_tool, str) else None
            return _error_envelope(
                ERROR_INVALID_REQUEST,
                "Request object must contain exactly the keys 'tool' and 'arguments'.",
                tool=tool_label,
                details={"missing_keys": missing_top, "extra_keys": extra_top},
            )

        tool_name = payload["tool"]
        if not isinstance(tool_name, str) or not tool_name:
            return _error_envelope(
                ERROR_INVALID_REQUEST,
                "Field 'tool' must be a non-empty string.",
                details={"received_type": type(tool_name).__name__},
            )

        # Explicit allowlist boundary: exact case-sensitive match, no fallback tool.
        if tool_name not in self._allowlist:
            return _error_envelope(
                ERROR_UNKNOWN_TOOL,
                f"Tool '{tool_name}' is not in the explicit allowlist.",
                tool=tool_name,
                details={
                    "requested_tool": tool_name,
                    "allowed_tools": list(self.allowed_tools),
                },
            )

        arguments = payload["arguments"]
        if not isinstance(arguments, dict):
            return _error_envelope(
                ERROR_INVALID_ARGUMENTS,
                "Field 'arguments' must be a JSON object with numeric fields 'a' and 'b'.",
                tool=tool_name,
                details={"received_type": type(arguments).__name__},
            )

        arg_keys = set(arguments.keys())
        missing_args = sorted(REQUIRED_ARGUMENT_KEYS - arg_keys)
        extra_args = sorted(arg_keys - REQUIRED_ARGUMENT_KEYS)
        if missing_args or extra_args:
            return _error_envelope(
                ERROR_INVALID_ARGUMENTS,
                "Arguments must contain exactly the keys 'a' and 'b'.",
                tool=tool_name,
                details={"missing_keys": missing_args, "extra_keys": extra_args},
            )

        invalid_fields: List[Dict[str, Any]] = []
        for field in ("a", "b"):
            value = arguments[field]
            if not _is_valid_number(value):
                invalid_fields.append(
                    {
                        "field": field,
                        "received_type": type(value).__name__,
                        "reason": "must be a finite int or float (bool, str, null, NaN, and Infinity are rejected)",
                    }
                )

        if invalid_fields:
            return _error_envelope(
                ERROR_INVALID_ARGUMENTS,
                "Numeric validation failed for one or more arguments.",
                tool=tool_name,
                details={"invalid_fields": invalid_fields},
            )

        a_val: Number = arguments["a"]
        b_val: Number = arguments["b"]
        handler = self._allowlist[tool_name]
        self.execution_log.append(
            {"tool": tool_name, "arguments": {"a": a_val, "b": b_val}}
        )
        result = handler(a_val, b_val)

        if not _is_valid_number(result):
            return _error_envelope(
                ERROR_NUMERIC_OVERFLOW,
                f"Tool '{tool_name}' produced a non-finite numeric result.",
                tool=tool_name,
                details={"a": a_val, "b": b_val},
            )

        return _success_envelope(tool_name, result)


def dispatch_json(raw_json: str) -> Dict[str, Any]:
    """Convenience single-call wrapper using the default allowlist."""
    return LocalToolDispatcher().dispatch_json(raw_json)


def dispatch_call(payload: Any) -> Dict[str, Any]:
    """Convenience single-call wrapper for an already-parsed JSON object."""
    return LocalToolDispatcher().dispatch_call(payload)


FIXTURE_CASES: Tuple[Dict[str, Any], ...] = (
    {
        "id": "valid_add",
        "category": "valid",
        "description": "Smallest canonical valid add(2, 3) call",
        "request_json": '{"tool": "add", "arguments": {"a": 2, "b": 3}}',
        "expected_ok": True,
        "expected_result": 5,
        "expected_error_code": None,
        "expected_executed_tools": ["add"],
    },
    {
        "id": "valid_multiply",
        "category": "valid",
        "description": "Smallest canonical valid multiply(2, 3) call",
        "request_json": '{"tool": "multiply", "arguments": {"a": 2, "b": 3}}',
        "expected_ok": True,
        "expected_result": 6,
        "expected_error_code": None,
        "expected_executed_tools": ["multiply"],
    },
    {
        "id": "boundary_add_zero",
        "category": "boundary",
        "description": "Additive zero identity boundary add(0, 0)",
        "request_json": '{"tool": "add", "arguments": {"a": 0, "b": 0}}',
        "expected_ok": True,
        "expected_result": 0,
        "expected_error_code": None,
        "expected_executed_tools": ["add"],
    },
    {
        "id": "boundary_multiply_zero",
        "category": "boundary",
        "description": "Zero annihilation boundary multiply(0, 5)",
        "request_json": '{"tool": "multiply", "arguments": {"a": 0, "b": 5}}',
        "expected_ok": True,
        "expected_result": 0,
        "expected_error_code": None,
        "expected_executed_tools": ["multiply"],
    },
    {
        "id": "boundary_negative_cancel",
        "category": "boundary",
        "description": "Signed integer cancellation boundary add(-1, 1)",
        "request_json": '{"tool": "add", "arguments": {"a": -1, "b": 1}}',
        "expected_ok": True,
        "expected_result": 0,
        "expected_error_code": None,
        "expected_executed_tools": ["add"],
    },
    {
        "id": "boundary_finite_float",
        "category": "boundary",
        "description": "Finite float boundary multiply(2.5, 4)",
        "request_json": '{"tool": "multiply", "arguments": {"a": 2.5, "b": 4}}',
        "expected_ok": True,
        "expected_result": 10.0,
        "expected_error_code": None,
        "expected_executed_tools": ["multiply"],
    },
    {
        "id": "invalid_unknown_tool",
        "category": "invalid",
        "description": "Unlisted tool 'divide' rejected by allowlist with zero executions",
        "request_json": '{"tool": "divide", "arguments": {"a": 6, "b": 2}}',
        "expected_ok": False,
        "expected_result": None,
        "expected_error_code": ERROR_UNKNOWN_TOOL,
        "expected_executed_tools": [],
    },
    {
        "id": "invalid_tool_case_boundary",
        "category": "invalid",
        "description": "Case mismatch 'ADD' rejected by case-sensitive allowlist",
        "request_json": '{"tool": "ADD", "arguments": {"a": 2, "b": 3}}',
        "expected_ok": False,
        "expected_result": None,
        "expected_error_code": ERROR_UNKNOWN_TOOL,
        "expected_executed_tools": [],
    },
    {
        "id": "invalid_string_a",
        "category": "invalid",
        "description": "Numeric string a='2' rejected without implicit coercion",
        "request_json": '{"tool": "add", "arguments": {"a": "2", "b": 3}}',
        "expected_ok": False,
        "expected_result": None,
        "expected_error_code": ERROR_INVALID_ARGUMENTS,
        "expected_executed_tools": [],
    },
    {
        "id": "invalid_bool_a",
        "category": "invalid",
        "description": "Boolean a=true rejected despite Python bool subclassing int",
        "request_json": '{"tool": "add", "arguments": {"a": true, "b": 3}}',
        "expected_ok": False,
        "expected_result": None,
        "expected_error_code": ERROR_INVALID_ARGUMENTS,
        "expected_executed_tools": [],
    },
    {
        "id": "invalid_missing_b",
        "category": "invalid",
        "description": "Missing required argument 'b' rejected before execution",
        "request_json": '{"tool": "multiply", "arguments": {"a": 2}}',
        "expected_ok": False,
        "expected_result": None,
        "expected_error_code": ERROR_INVALID_ARGUMENTS,
        "expected_executed_tools": [],
    },
    {
        "id": "invalid_extra_arg",
        "category": "invalid",
        "description": "Unexpected extra argument 'c' rejected by strict schema",
        "request_json": '{"tool": "add", "arguments": {"a": 2, "b": 3, "c": 4}}',
        "expected_ok": False,
        "expected_result": None,
        "expected_error_code": ERROR_INVALID_ARGUMENTS,
        "expected_executed_tools": [],
    },
    {
        "id": "invalid_json_syntax",
        "category": "invalid",
        "description": "Truncated JSON payload rejected as INVALID_JSON",
        "request_json": '{"tool": "add", "arguments": {"a": 2, "b":',
        "expected_ok": False,
        "expected_result": None,
        "expected_error_code": ERROR_INVALID_JSON,
        "expected_executed_tools": [],
    },
    {
        "id": "invalid_json_nan",
        "category": "invalid",
        "description": "Non-standard JSON constant NaN rejected as INVALID_JSON",
        "request_json": '{"tool": "add", "arguments": {"a": NaN, "b": 3}}',
        "expected_ok": False,
        "expected_result": None,
        "expected_error_code": ERROR_INVALID_JSON,
        "expected_executed_tools": [],
    },
)


def run_fixture_suite(
    cases: Sequence[Mapping[str, Any]] = FIXTURE_CASES,
) -> Dict[str, Any]:
    """Run all local fixture cases in isolated dispatchers and verify outcomes."""
    results: List[Dict[str, Any]] = []
    all_passed = True

    for case in cases:
        dispatcher = LocalToolDispatcher()
        response = dispatcher.dispatch_json(case["request_json"])
        executed_tools = [entry["tool"] for entry in dispatcher.execution_log]
        actual_error_code = (
            response["error"]["code"] if response["error"] is not None else None
        )

        matched = (
            response["ok"] is case["expected_ok"]
            and response["result"] == case["expected_result"]
            and type(response["result"]) is type(case["expected_result"])
            and actual_error_code == case["expected_error_code"]
            and executed_tools == case["expected_executed_tools"]
        )
        if not matched:
            all_passed = False

        results.append(
            {
                "id": case["id"],
                "category": case["category"],
                "description": case["description"],
                "request_json": case["request_json"],
                "expected": {
                    "ok": case["expected_ok"],
                    "result": case["expected_result"],
                    "error_code": case["expected_error_code"],
                    "executed_tools": case["expected_executed_tools"],
                },
                "actual": {
                    "response": response,
                    "executed_tools": executed_tools,
                },
                "passed": matched,
            }
        )

    return {
        "fixture_scope": "local_contract_fixture_only_not_mcp_transport",
        "allowed_tools": list(ALLOWLIST_TOOLS),
        "total_cases": len(results),
        "all_passed": all_passed,
        "cases": results,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Local JSON tool-dispatch contract fixture for add(a, b) and "
            "multiply(a, b). Not a full MCP transport implementation."
        )
    )
    parser.add_argument(
        "--call",
        dest="call_json",
        help="Dispatch a single raw JSON tool call and print the response envelope.",
    )
    args = parser.parse_args(argv)

    if args.call_json is not None:
        response = dispatch_json(args.call_json)
        print(json.dumps(response, indent=2))
        return 0 if response["ok"] else 1

    report = run_fixture_suite()
    print(json.dumps(report, indent=2))
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
