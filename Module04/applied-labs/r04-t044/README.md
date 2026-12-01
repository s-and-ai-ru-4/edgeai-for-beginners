# R04-T044 — Optimization-stage ordering with an offline service adapter

A small lab for [Section 4: OpenVINO Toolkit Optimization Suite](../../04.openvino.md).

The optimization pipeline has a fixed order: `export` writes the OpenVINO IR,
`quantize` consumes that IR, `benchmark` measures the quantized model. A plan is
only meaningful if the stages appear in that order **and** every stage consumes an
artifact that already exists — the input model, or the output of an earlier stage.

This lab checks that before running anything, and keeps the external dependency
(the real OpenVINO toolkit) behind one callable:

```
adapter(stage, input_artifact_id) -> output_artifact_id
```

> **The bundled adapter is a simulation (a mock).** `DeterministicAdapter` never
> imports OpenVINO, never reads or writes a model, and never measures latency. It
> returns invented, predictable IDs.

## Prerequisites

- Python 3 (3.9 or newer is what this lab was checked with)
- **Standard library only** — no `openvino`, no `nncf`, no model download, no GPU

## Invocation

From the repository root:

```bash
python3 Module04/applied-labs/r04-t044/example.py
```

Expected output:

```
optimization plan: [export, quantize, benchmark]
validated before execution; each stage records its input and output artifact:
  export    base-model    -> export-1
  quantize  export-1      -> quantize-1
  benchmark quantize-1    -> benchmark-1
accepted: 3 stages recorded

optimization plan: [benchmark, quantize]
rejected: stage 'quantize' cannot follow 'benchmark'; the order is export, quantize, benchmark
```

## Fixture

Each plan entry declares the artifact it consumes (`input`) and the one it will
produce (`output`). Declaring the output is what makes the whole plan checkable
up front — validation never has to run a stage to learn its result.

Accepted plan — `[export, quantize, benchmark]`:

```python
[
    {"stage": "export",    "input": "base-model",  "output": "export-1"},
    {"stage": "quantize",  "input": "export-1",    "output": "quantize-1"},
    {"stage": "benchmark", "input": "quantize-1",  "output": "benchmark-1"},
]
```

Records each stage's input and output artifact IDs, and the run is accepted.

Boundary cases:

| Plan | Behaviour |
| --- | --- |
| `[export]` only | Accepted; one record, `base-model -> export-1`. |
| `[]` (empty) | **Accepted** with zero records. There is nothing to run, so there is nothing to order or resolve — this is a documentation decision, not an oversight. |

Rejected cases:

| Plan | Rejection |
| --- | --- |
| `benchmark` before `quantize` | `PlanValidationError`: stage 'quantize' cannot follow 'benchmark' |
| `quantize` before `export` | `PlanValidationError`: stage 'export' cannot follow 'quantize' |
| any stage whose `input` is neither supplied up front nor produced earlier | `PlanValidationError`: stage 'export' references unknown artifact 'mystery-model' |

A rejected plan is validated in full before execution, so **the adapter is never
called** — there are no calls to count, no partial artifacts and nothing to roll
back. That is asserted directly in
`test_rejected_plan_never_calls_the_adapter`.

## What the mock does NOT establish

Everything below is real-service behaviour that this lab deliberately does not
test. A passing run here says nothing about any of it:

- that real OpenVINO `export` (model conversion to IR) succeeds for any model, or
  that the resulting IR is valid, loadable or numerically equivalent;
- that real NNCF quantization (post-training quantization or weight compression)
  succeeds, or that calibration data is sufficient;
- that a real benchmark runs on any device, or that it reports usable numbers;
- anything about accuracy: no model is evaluated, so no accuracy drop from
  quantization is measured;
- anything about latency, throughput or memory: `benchmark-1` is a string, not a
  measurement;
- hardware behaviour of any kind — CPU/GPU/NPU dispatch, precision support,
  plugin availability, model caching;
- real artifact formats and layouts: the `.xml`/`.bin` pair, tokenizer files and
  directory structure of a converted model;
- the actual cost, duration or failure modes of the stages, including partial
  writes and disk usage.

The adapter is a stand-in for the *contract* (one call in, one artifact ID out),
not for the toolkit.

## Why this is worth doing

The examples in the lesson run the pipeline eagerly, so a misordered or dangling
plan only surfaces after OpenVINO has already spent time converting a model. This
lab moves that check in front of execution and behind an interface, which is why
the ordering rules can be exercised on a laptop with nothing installed.

## Tests and reproducible check

```bash
python3 -m unittest discover -s Module04/applied-labs/r04-t044 -p "test_*.py"
python3 Module04/applied-labs/r04-t044/check.py           # exit 0
python3 Module04/applied-labs/r04-t044/check.py --break   # must fail (exit 1)
```

`check.py` writes `inputs.json`, `results.json` and `tool_versions.json` to
`work/R04-T044/` at the repository root, and exits nonzero if any scenario
disagrees with its expected result. `--break` injects a deliberately wrong
expected artifact ID so the check fails with an `AssertionError`, demonstrating
that the assertions actually bite.

## Files

| File | Purpose |
| --- | --- |
| `example.py` | `validate_plan`, `run_plan`, `DeterministicAdapter`, runnable demo |
| `test_example.py` | `unittest` coverage: normal, boundary and failure plans (12 tests) |
| `check.py` | Scenario check with saved evidence; `--break` for fault injection |
