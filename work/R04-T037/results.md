# R04-T037 Check Evidence

- **Task:** R04-T037 (optimization-stage ordering — worked example with checks)
- **Tool Versions:** Python 3.9.6 (`python3 -m unittest`), macOS

## Inputs & Expected vs. Actual Results

1. **Worked example `[export, quantize, benchmark]` (`raw-model-v1 -> onnx-fp32-v1 -> onnx-int8-v1 -> bench-report-v1`):** Expected `accepted=true`. Actual: `accepted=true` with recorded provenance.
2. **`benchmark` before `quantize`:** Expected `accepted=false, error_code="INVALID_STAGE_ORDER"`. Actual: Matches expected.
3. **Unknown artifact reference (`missing-model`):** Expected `accepted=false, error_code="UNKNOWN_ARTIFACT"`. Actual: Matches expected.
4. **Empty plan `[]`:** Expected `accepted=false, error_code="EMPTY_PLAN"`. Actual: Matches expected.

## Automated Check Command

```bash
python3 -m unittest discover -s Module04/applied-labs/r04-t037 -p "test_*.py" -v
```

Output: `Ran 5 tests in 0.035s — OK` (exit code 0).
