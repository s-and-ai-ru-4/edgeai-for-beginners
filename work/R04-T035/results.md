# R04-T035 Check Evidence

- **Task:** R04-T035 (typed tool dispatch — refactor the teaching example)
- **Tool Versions:** Python 3.9.6 (`python3 -m unittest`), macOS

## Inputs & Expected vs. Actual Results

1. `{"tool": "add", "args": {"a": 2, "b": 3}}`: Expected `ok=true, result=5`. Actual: `ok=true, result=5`.
2. `{"tool": "multiply", "args": {"a": 2, "b": 3}}`: Expected `ok=true, result=6`. Actual: `ok=true, result=6`.
3. `{"tool": "divide", "args": {"a": 2, "b": 3}}`: Expected `ok=false, error.code="UNKNOWN_TOOL"`, no tool executed. Actual: Matches expected.
4. `{"tool": "add", "args": {"a": "2", "b": 3}}`: Expected `ok=false, error.code="INVALID_ARG_TYPE"`, no tool executed. Actual: Matches expected.
5. Before/after equivalence (`dispatch_tool_baseline` vs `dispatch_tool` with extracted `validate_tool_request`): Identical outputs and execution logs across all 7 fixture inputs.

## Automated Check Command

```bash
python3 -m unittest discover -s Module05/applied-labs/r04-t035 -p "test_*.py" -v
```

Output: `Ran 4 tests in 0.037s — OK` (exit code 0).
