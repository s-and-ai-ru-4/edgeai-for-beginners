# R04-T035: Typed Tool Dispatch (Refactor Teaching Example)

This applied lab extends [Section 4: Deployment - Production-Ready Model Implementation](../../04.SLMOps.Deployment.md) with a local JSON tool-dispatch contract fixture.

## Scope & Simulation Notice

- **Local contract fixture:** Dispatches `add(a, b)` and `multiply(a, b)` through an explicit allowlist and numeric validation. This is a local contract fixture, **not** a full MCP transport or live model server.
- **Refactoring focus:** `dispatch_tool_baseline` is the monolithic baseline; `dispatch_tool` extracts `validate_tool_request` as a named responsibility while preserving the exact output contract and proving that failed calls never execute any tool.

## Prerequisites

- Python 3 standard library (`python3`, no external packages, no model download, no GPU).

## Invocation

```bash
python3 Module05/applied-labs/r04-t035/example.py
```

## Expected Output

- `add(2, 3)` → `ok: true`, `result: 5`
- `multiply(2, 3)` → `ok: true`, `result: 6`
- `divide(2, 3)` → `ok: false`, `error.code: "UNKNOWN_TOOL"`
- `add("2", 3)` → `ok: false`, `error.code: "INVALID_ARG_TYPE"`

## Automated Checks

```bash
python3 -m unittest discover -s Module05/applied-labs/r04-t035 -p "test_*.py"
```
