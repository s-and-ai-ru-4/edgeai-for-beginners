# R04-T053: Quantization Error Budget — Compare Two Approaches

**Task:** R04-T053 (2 of 5) — compare-two-approaches lesson extension
**Lesson extended:** [Module02/04.BitNETFamily.md](../../04.BitNETFamily.md), Section 4 - BitNET Family Fundamentals
**Student:** Rehan Hussain (2601010282)

## Why this is here

Section 4 describes BitNET's extreme (ternary, ~1.58-bit) weight
quantization at a conceptual level, and shows several illustrative code
samples for loading, serving, fine-tuning, and benchmarking real BitNET
models. Those samples require a GPU/CPU runtime, downloaded model
weights, and in some cases `bitnet.cpp` — they are **not executed** as
part of the lesson and are not run by this lab.

This applied lab instead asks a narrower, fully-testable question: what
does "quantize to a small integer range and reconstruct" actually look
like, arithmetically, for an ordinary signed 8-bit range? It does **not**
reproduce BitNET's ternary {-1, 0, +1} scheme or claim anything about
BitNET's real performance, hardware speedups, or energy numbers (those
figures, quoted elsewhere in the lesson, come from Microsoft's published
BitNET research). It is a separate, simpler teaching tool for one idea
behind any quantization scheme: a bounded range plus a rounding rule
creates an **error budget**, and values outside the range get clipped.

### Status: TESTED, REAL EXECUTION

Everything in this lab runs today, with Python's standard library only,
no network access, no GPU, and no `bitnet.cpp` dependency. This is
unlike the hardware/cloud-dependent examples elsewhere in Section 4,
which are illustrative and not run as part of this lab or lesson.

## What's implemented

`quantize_int8(value, scale)` / `dequantize_int8(quantized, scale)` in
[`example.py`](./example.py):

```
quantized      = clip(round(value / scale), -127, 127)
reconstructed  = quantized * scale
```

- `scale` must be a positive number — a nonpositive scale raises
  `ValueError` in both functions.
- The quantized value is clipped to the symmetric signed-int8 range
  `[-127, 127]`.

### Fixture, invocation, and expected output

```python
from example import quantize_int8, dequantize_int8

fixture = [-1, 0, 1]
scale = 0.1

quantized = [quantize_int8(v, scale) for v in fixture]
# quantized == [-10, 0, 10]

reconstructed = [dequantize_int8(q, scale) for q in quantized]
# reconstructed == [-1.0, 0.0, 1.0]  (exact round trip)

quantize_int8(20, scale)   # == 127 (clipped)
quantize_int8(1, 0.0)      # raises ValueError (nonpositive scale)
```

## Comparing two approaches

`compare_quantizers(values, scale)` runs **two independently written**
calculations on the same inputs:

1. `quantize_int8` — uses Python's built-in `round()` (round-half-to-even).
2. `independent_round_half_away_from_zero` — a separately written
   function that rounds halves away from zero using plain arithmetic
   (`int(x + 0.5)` / `int(x - 0.5)`), then applies the same clip.

For every value in this lab's fixtures, scaling never lands exactly on
a `.5` boundary, so the two rounding rules agree — and a match between
two independently implemented functions on identical inputs is a real
cross-check, not a restatement of the same code path. See
`ComparisonTests` in `test_example.py` and the "Direct vs. independent
calculation" section of `example.py`'s demo output.

## Normal, boundary, and failure scenarios

| Scenario | Input | Expected result |
|---|---|---|
| Normal | `[-1, 0, 1]`, scale `0.1` | Quantized `[-10, 0, 10]`; reconstructs exactly to `[-1.0, 0.0, 1.0]` |
| Boundary | `20`, scale `0.1` | Clips to `127` (`QUANT_MAX`) |
| Boundary | `-20`, scale `0.1` | Clips to `-127` (`QUANT_MIN`) |
| Boundary | `12.7`, scale `0.1` | Quantizes to exactly `127`, no clipping needed |
| Failure | scale `0.0` or negative | `ValueError` raised, nothing silently computed |

## Files

- `example.py` — `quantize_int8`, `dequantize_int8`,
  `independent_round_half_away_from_zero`, `compare_quantizers`, and a
  runnable demo (`python3 example.py`).
- `test_example.py` — 13 unit tests covering normal, boundary, and
  failure scenarios, plus the two-approach comparison.

## Running the checks

From this directory:

```bash
python3 -m unittest discover -p "test_*.py"
```

Or from the repository root (as used for this task's evidence):

```bash
python3 -m unittest discover -s Module02/applied-labs/r04-t053 -p "test_*.py"
```

All 13 tests pass and the command exits `0`. `test_a_wrong_expected_quantized_list_would_fail`
documents, with an explicit `assertNotEqual`, the kind of wrong result
(e.g. a dropped sign) that would make `test_fixture_quantizes_as_expected`
fail; a quick manual check confirms a genuinely wrong expectation does
make `python3 -m unittest` exit non-zero.
