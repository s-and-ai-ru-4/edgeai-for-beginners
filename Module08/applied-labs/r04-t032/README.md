# Module 08 Applied Lab (`r04-t032`): Local JSON Tool-Dispatch Contract Fixture

This applied lab extends the `## Overview` section of [Module08/06.ModelsAsTools.md](../../06.ModelsAsTools.md) with a minimal, deterministic Python contract fixture for allowlisted JSON tool dispatch.

## How This Illustrates the Lesson (and Where Its Simplifications Stop)

In [Module08/06.ModelsAsTools.md](../../06.ModelsAsTools.md), models are wrapped behind a registry (`ModelRouter`), structured JSON outputs (`domain/analyst.py`), and structured error reporting (`ProductionModelRouter`). This lab isolates four contract invariants that sit underneath any tool-calling workflow:

1. **Tool name & explicit allowlist**: Only tools registered in `ALLOWLIST_TOOLS = ("add", "multiply")` can run. There is no dynamic attribute lookup, `eval`, or fallback to a default tool.
2. **Argument schema & numeric validation**: Requests must be strict RFC 8259 JSON objects with exact keys `{"tool", "arguments"}`, where `arguments` has exact keys `{"a", "b"}` and finite numeric values (`int` or finite `float`).
3. **Dispatch isolation**: All parsing, allowlist, and schema checks run before handler invocation. A failed call executes zero handlers and cannot fall back to or trigger another tool.
4. **Structured error envelope**: Every response returns the same 4-field JSON envelope (`ok`, `tool`, `result`, `error`), with machine-readable error codes (`INVALID_JSON`, `INVALID_REQUEST`, `UNKNOWN_TOOL`, `INVALID_ARGUMENTS`, `NUMERIC_OVERFLOW`).

### Explicit Scope and Simulation Limitations

> **Local Contract Fixture Only (Simulated Tool Calls)**: This lab uses hand-authored local JSON fixtures and pure in-process Python arithmetic functions (`add`, `multiply`). It is **not** a full Model Context Protocol (MCP) transport implementation—there is no JSON-RPC 2.0 framing, stdio/SSE/HTTP transport, capability negotiation, or session lifecycle. It does **not** run Foundry Local, Azure AI Foundry, any LLM/SLM, GPU/NPU hardware, or paid cloud service, and makes no claims about real hardware latency, cloud behavior, or trained-model performance.

## Exact Boundary Decisions

| Category | Case | Input JSON | Expected Outcome | Exact Boundary Decision |
| --- | --- | --- | --- | --- |
| **Smallest valid** | `add(2, 3)` | `{"tool": "add", "arguments": {"a": 2, "b": 3}}` | `ok: true`, `result: 5` (`int`), executed: `["add"]` | Canonical allowlisted call with two integer arguments |
| **Smallest valid** | `multiply(2, 3)` | `{"tool": "multiply", "arguments": {"a": 2, "b": 3}}` | `ok: true`, `result: 6` (`int`), executed: `["multiply"]` | Canonical allowlisted call with two integer arguments |
| **Boundary (valid)** | `add(0, 0)` | `{"tool": "add", "arguments": {"a": 0, "b": 0}}` | `ok: true`, `result: 0` (`int`), executed: `["add"]` | Zero is accepted as a valid finite integer (not falsy-rejected) |
| **Boundary (valid)** | `multiply(0, 5)` | `{"tool": "multiply", "arguments": {"a": 0, "b": 5}}` | `ok: true`, `result: 0` (`int`), executed: `["multiply"]` | Zero annihilation produces exact `0` |
| **Boundary (valid)** | `add(-1, 1)` | `{"tool": "add", "arguments": {"a": -1, "b": 1}}` | `ok: true`, `result: 0` (`int`), executed: `["add"]` | Signed negative integers are accepted |
| **Boundary (valid)** | `multiply(2.5, 4)` | `{"tool": "multiply", "arguments": {"a": 2.5, "b": 4}}` | `ok: true`, `result: 10.0` (`float`), executed: `["multiply"]` | Finite floats are accepted alongside ints |
| **Invalid (allowlist)** | Unknown tool `divide` | `{"tool": "divide", "arguments": {"a": 6, "b": 2}}` | `ok: false`, `code: "UNKNOWN_TOOL"`, executed: `[]` | Unlisted tools are rejected with no fallback tool execution |
| **Invalid (allowlist boundary)** | Case mismatch `ADD` | `{"tool": "ADD", "arguments": {"a": 2, "b": 3}}` | `ok: false`, `code: "UNKNOWN_TOOL"`, executed: `[]` | Allowlist lookup is exact and case-sensitive (no silent normalization) |
| **Invalid (type boundary)** | String `a = "2"` | `{"tool": "add", "arguments": {"a": "2", "b": 3}}` | `ok: false`, `code: "INVALID_ARGUMENTS"`, executed: `[]` | Numeric strings are rejected (no implicit `"2" -> 2` coercion) |
| **Invalid (Python `bool` boundary)** | Boolean `a = true` | `{"tool": "add", "arguments": {"a": true, "b": 3}}` | `ok: false`, `code: "INVALID_ARGUMENTS"`, executed: `[]` | `bool` is explicitly rejected even though `isinstance(True, int)` is `True` in Python |
| **Invalid (schema boundary)** | Missing `b` or extra `c` | `{"tool": "multiply", "arguments": {"a": 2}}` | `ok: false`, `code: "INVALID_ARGUMENTS"`, executed: `[]` | Argument keys must match `{"a", "b"}` exactly |
| **Invalid (JSON / non-finite boundary)** | Truncated JSON or `NaN` | `{"tool": "add", "arguments": {"a": NaN, "b": 3}}` | `ok: false`, `code: "INVALID_JSON"`, executed: `[]` | Strict RFC 8259 JSON; `NaN`/`Infinity` constants and malformed JSON are rejected pre-dispatch |

## Prerequisites

- Python 3.8+ (standard library only; no `pip install`, no model download, no external service or GPU required)
- Local checkout of this repository

## Exact Invocation and Expected Output

Run the full built-in fixture suite from the repository root:

```bash
python3 Module08/applied-labs/r04-t032/example.py
```

Run individual JSON calls from the repository root:

```bash
# Valid add(2, 3) -> 5 (exit code 0)
python3 Module08/applied-labs/r04-t032/example.py --call '{"tool": "add", "arguments": {"a": 2, "b": 3}}'

# Valid multiply(2, 3) -> 6 (exit code 0)
python3 Module08/applied-labs/r04-t032/example.py --call '{"tool": "multiply", "arguments": {"a": 2, "b": 3}}'

# Invalid unknown tool -> structured UNKNOWN_TOOL error (exit code 1)
python3 Module08/applied-labs/r04-t032/example.py --call '{"tool": "divide", "arguments": {"a": 6, "b": 2}}'

# Invalid string a -> structured INVALID_ARGUMENTS error (exit code 1)
python3 Module08/applied-labs/r04-t032/example.py --call '{"tool": "add", "arguments": {"a": "2", "b": 3}}'
```

Expected JSON response envelopes for the four canonical calls above:

```json
{"ok": true, "tool": "add", "result": 5, "error": null}
{"ok": true, "tool": "multiply", "result": 6, "error": null}
{"ok": false, "tool": "divide", "result": null, "error": {"code": "UNKNOWN_TOOL", "message": "Tool 'divide' is not in the explicit allowlist.", "details": {"requested_tool": "divide", "allowed_tools": ["add", "multiply"]}}}
{"ok": false, "tool": "add", "result": null, "error": {"code": "INVALID_ARGUMENTS", "message": "Numeric validation failed for one or more arguments.", "details": {"invalid_fields": [{"field": "a", "received_type": "str", "reason": "must be a finite int or float (bool, str, null, NaN, and Infinity are rejected)"}]}}}
```

## Automated Checks

Run the `unittest` suite in a fresh process from the repository root:

```bash
python3 -m unittest discover -s Module08/applied-labs/r04-t032 -p "test_*.py" -v
```

This command reports a non-zero test count and exits `0` when all assertions pass, or exits non-zero when any assertion fails (for example, if a handler returns a wrong arithmetic result or executes a tool on an invalid call).
