# R04-T043 - Teacher/student cross-entropy with a state trace

A small, offline teaching example for
[`Module05/02.SLMOps-Distillation.md`](../../02.SLMOps-Distillation.md).

> **This is a small teaching simulation.** There is no teacher model and no
> student model, nothing is trained or downloaded, and no hardware or cloud
> service is involved. Two probability vectors are supplied by hand, and the
> cross-entropy between them is computed directly.

## What it shows

Distillation trains a student against the teacher's *whole* probability vector,
not just its top label. This lab computes that quantity for two supplied
vectors and records the intermediate state after each class:

- each distribution is validated (non-empty, finite, no negatives, sums to 1
  within `1e-9`),
- the term for class `i` is `-p_i * ln(max(q_i, 1e-12))`, using the floor
  constant `FLOOR = 1e-12` so a zero student probability cannot crash `log`,
- the final value is the running total of those terms, and the trace keeps each
  term together with the `p_i`, `q_i` and effective `q_i` that produced it.

The invariant under test is that the recorded trace explains the final number:
the sum of the per-step terms equals the returned cross-entropy, and every
recorded term can be recomputed from its own recorded state.

## Prerequisites

Python 3 standard library only (`math`, `dataclasses`, `unittest`, `json`,
`argparse`, `pathlib`). No `pip install`, no OpenVINO/PyTorch, no model
download, no GPU, no account.

## Files

| File | Purpose |
| --- | --- |
| `example.py` | `validate_distribution`, `cross_entropy_with_trace`, `trace_sum`, `trace_invariant_error`, `main()` demo |
| `test_example.py` | 18 `unittest` tests: normal, boundary and failure cases |
| `check.py` | Runs 8 scenarios, writes evidence to `work/R04-T043/`, exits non-zero on failure |
| `README.md` | This file |

## Invocation

From the repository root:

```bash
python3 -m unittest discover -s Module05/applied-labs/r04-t043 -p "test_*.py"
python3 Module05/applied-labs/r04-t043/check.py
python3 Module05/applied-labs/r04-t043/check.py --break
python3 Module05/applied-labs/r04-t043/example.py
```

`check.py` writes `inputs.json`, `results.json` and `tool_versions.json` into
`work/R04-T043/` at the repository root (that directory is not committed).
`--break` adds `1.0` to the first scenario's expected value on purpose, so the
run must end in `AssertionError` with a non-zero exit code.

## Fixtures

| Scenario | Teacher | Student | Expected |
| --- | --- | --- | --- |
| normal | `[1, 0]` | `[0.5, 0.5]` | `ln 2` = 0.693147180560 |
| boundary: identical one-hot | `[1, 0]` | `[1, 0]` | `0.0` |
| boundary: zero in student | `[1, 0]` | `[0, 1]` | `-ln(1e-12)` = 27.631021115929 |
| boundary: single element | `[1]` | `[1]` | `0.0` |
| failure: negative probability | `[1.5, -0.5]` | `[0.5, 0.5]` | `DistributionError` |
| failure: does not sum to 1 | `[1, 0]` | `[0.5, 0.4]` | `DistributionError` |
| failure: length mismatch | `[0.5, 0.5]` | `[0.5, 0.25, 0.25]` | `DistributionError` |
| failure: empty input | `[]` | `[]` | `DistributionError` |

A one-element distribution is only valid as `[1.0]`, since it has to sum to 1;
`[1.0]` against `[0.25]` is rejected as a malformed distribution.

## Expected output

`python3 Module05/applied-labs/r04-t043/example.py`:

```text
teacher: (1.0, 0.0)
student: (0.5, 0.5)
floor: 1e-12
step 0: p=1 q=0.5 term=0.693147
step 1: p=0 q=0.5 term=0.000000
trace sum: 0.693147
cross-entropy: 0.693147
ln(2): 0.693147
invariant difference: 0.000e+00

student with a zero: (0, 1)
step 0 floor applied: True
step 0 effective q: 1e-12
cross-entropy: 27.631021
```

`python3 Module05/applied-labs/r04-t043/check.py` ends with:

```text
[PASS] normal: teacher [1, 0] vs student [0.5, 0.5]: expected 0.693147180560, actual 0.693147180560, trace sum 0.693147180560
...
8/8 scenarios passed
```

With `--break` the same run prints `[FAIL]` for the first scenario and then
raises:

```text
AssertionError: 1 scenario(s) failed: normal: teacher [1, 0] vs student [0.5, 0.5]
```

## What the simulation does NOT establish

- **Nothing about a trained teacher or student.** The vectors are literals; no
  model produced them, so the numbers say nothing about how well any real
  student learns from any real teacher.
- **No temperature scaling, softmax, gradient step or optimizer.** The lesson's
  `temperature` hyperparameter and the training loop are not modelled here.
- **No dataset, batching, epochs or evaluation.** There is no accuracy,
  perplexity or latency result, and none of the case-study numbers in the
  lesson are reproduced or verified.
- **No numerical-stability guarantee for real workloads.** `1e-12` is a
  teaching floor that keeps `log` finite; it is not a claim about how
  low-precision or quantized training behaves, and the choice of floor changes
  the reported value for zero-probability classes.
- **No performance, memory, cost or hardware claim.**

## The two-sentence summary

The example makes the lesson's loss concrete: `-sum(p * ln(q))` is computed
against the teacher's full vector, so `[1, 0]` versus `[0.5, 0.5]` costs
`ln 2` while an exact match costs about `0`, and every per-class term is kept
so the total can be re-derived and checked. Its simplifications stop where a
real distillation run begins - no model, no temperature, no data, and a floor
chosen for arithmetic rather than for learning.
