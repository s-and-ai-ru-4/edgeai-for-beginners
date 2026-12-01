# R04-T037: Optimization-Stage Ordering (Worked Example with Checks)

This applied lab extends [Section 6: Edge AI Development Workflow Synthesis](../../06.workflow-synthesis.md) with a local pipeline-validation example.

## Worked Input-to-Output Explanation

1. **Initial artifact:** `["raw-model-v1"]`.
2. **Stage 1 (`export`):** Consumes `raw-model-v1` and produces `onnx-fp32-v1`.
3. **Stage 2 (`quantize`):** Consumes `onnx-fp32-v1` (now known) and produces `onnx-int8-v1`.
4. **Stage 3 (`benchmark`):** Consumes `onnx-int8-v1` (now known) and produces `bench-report-v1`.
5. **Result:** Because `export -> quantize -> benchmark` matches the required order and every `input_artifact` exists prior to use, `validate_optimization_plan` returns `accepted: true` with full provenance. Reordering `benchmark` before `quantize` fails with `INVALID_STAGE_ORDER`, and referencing an unknown artifact fails with `UNKNOWN_ARTIFACT`.

## Scope & Simulation Notice

- Validates synthetic stage descriptors and artifact IDs only (`simulation_mode: true`). Does not run model export, quantization, or hardware benchmarking.

## Prerequisites

- Python 3 standard library (`python3`).

## Invocation

```bash
python3 Module04/applied-labs/r04-t037/example.py
```

## Automated Checks

```bash
python3 -m unittest discover -s Module04/applied-labs/r04-t037 -p "test_*.py"
```
