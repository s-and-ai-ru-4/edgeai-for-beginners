# R04-T039: Quantization error budget — scenario assessment

Local, deterministic example for *Module02/04.BitNETFamily.md*, Section 4.

## Run

Prerequisites: Python 3 standard library only. No model download, paid provider, GPU or device.

```bash
python3 -m unittest discover -s Module02/applied-labs/r04-t039 -p "test_*.py"
```

## Contract

| Input | Scale | Quantized | Reconstructed | Error |
|---|---|---|---|---|
| `[-1, 0, 1]` | 0.1 | `[-10, 0, 10]` | `[-1.0, 0.0, 1.0]` | 0.0 each |
| `[20]` | 0.1 | `[127]` (clipped) | `[12.7]` | 7.3 |
| `[-20]` | 0.1 | `[-127]` (clipped) | `[-12.7]` | 7.3 |
| `[12.7]` | 0.1 | `[127]` (exact edge) | `[12.7]` | 0.0 |
| any | 0 or negative | `ValueError` | — | — |

## Two approaches compared (identical inputs)

1. **Direct**: `quantize()` divides by scale, rounds with `round()`, clips to [−127, 127].
2. **Independent**: the test table contains hand-computed expected results verified by arithmetic in `test_independent` subtests.

## Applied questions

### Q1 — Predict an output
**Question:** What is the quantized output of `[-1, 0, 1]` with `scale = 0.1`?

**Rationale:** Each value *v* is divided by 0.1, giving [−10, 0, 10]. All results are within [−127, 127], so no clipping occurs. `round()` does not change integer-valued results.

**Executable check:** `test_q1_predict_output` in `test_example.py`.

### Q2 — Diagnose a failure
**Question:** Value 20 with `scale = 0.1` reconstructs as 12.7, not 20. What went wrong and what is the reconstruction error?

**Rationale:** 20 / 0.1 = 200, which exceeds 127 and is clipped. Dequantizing gives 127 × 0.1 = 12.7. The error is |20 − 12.7| = 7.3, entirely caused by clipping.

**Executable check:** `test_q2_diagnose_failure` in `test_example.py`.

### Q3 — Choose a boundary policy
**Question:** Should the symmetric int8 quantizer clip to ±127 or ±128?

**Rationale:** Signed int8 can represent [−128, 127], but symmetric quantizers typically restrict to [−127, 127] so that |min| == max. This avoids an asymmetric representable range that would bias the zero point.

**Executable check:** `test_q3_boundary_policy` in `test_example.py`.

## Limitations

- **SIMULATION**: the quantizer is a plain symmetric int8 teaching approximation, **not** BitNet's real ternary / 1.58-bit scheme and **not** a trained model.
- Makes no claim about real hardware, cloud service behaviour or trained-model performance.
