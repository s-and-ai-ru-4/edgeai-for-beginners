# Applied Lab R04-T048: Qualcomm QNN Platform-Compatibility Preflight & Scenario Assessment

Extends [Module04/07.QualcommQNN.md](../../07.QualcommQNN.md) (*Section 7 : Qualcomm QNN (Qualcomm Neural Network) Optimization Suite*) with a manifest-driven, hardware-independent platform preflight checker and three applied assessment questions with rationales and executable checks.

## How This Illustrates the Lesson (and Scope Limits)

`Module04/07.QualcommQNN.md` defines platform requirements across *Prerequisites* (lines 42-46) and QNN compiler/converter commands (lines 162, 233, 236):
- **Development OS**: `Linux` or `Windows` (`Linux or Windows development environment`)
- **Target architectures**: `x86_64` (`-t x86_64-linux-clang`) and `aarch64` (`-t aarch64-android` with Android NDK)
- **Backends**: `htp` (Hexagon NPU), `gpu` (Adreno GPU), `cpu` (Kryo CPU) from `--target_backends htp,gpu,cpu`
- **Explicit unknowns**: specific Linux distro/Windows build, QNN SDK version, Snapdragon SoC model, and physical hardware vs. simulator selection.

`example.py` parses these exact rules from `Module04/07.QualcommQNN.md`, records the source line numbers and verbatim quotes in every output, and checks target-platform fixtures **without probing host hardware or loading QNN shared libraries**.

### Where Simplifications Stop (Explicit Simulation Boundaries)
- Evaluates declarative JSON target manifests only; does not require QNN SDK, Android NDK, `qnn-onnx-converter`, `libQnn*.so`, or Qualcomm silicon.
- Makes no claims about real Qualcomm NPU/GPU/CPU performance, power draw, or model accuracy.

## Scenario Assessment (3 Applied Questions)

Running `--assess` executes and verifies all three applied questions:

1. **Q1 — Predict an output**: Given `{os='linux', architecture='x86_64', backend='htp'}`, predict `status='pass'`, `compatible=True`, `mismatched_fields=[]`, `missing_fields=[]`.
   - *Rationale*: Every field matches the lesson rules (`Linux or Windows`, `-t x86_64-linux-clang`, `--target_backends htp,gpu,cpu`).
2. **Q2 — Diagnose a failure**: Given `{os='linux', architecture='armv7l', backend='htp'}`, diagnose `error_code='PLATFORM_MISMATCH'`, `mismatched_fields=['architecture']`, `missing_fields=[]`.
   - *Rationale*: `linux` and `htp` are valid, whereas `armv7l` (32-bit ARM) is neither `x86_64` nor `aarch64`, so the checker isolates `architecture`.
3. **Q3 — Choose a boundary policy**: When `{os='linux', architecture='x86_64'}` omits `backend`, choose **Policy B (fail-closed and report `missing_fields=['backend']`)** over Policy A (silently guessing `'cpu'`).
   - *Rationale*: Lesson backends `htp`, `gpu`, and `cpu` require different precision modes (`int8`/`fp16`/`fp32`), tensor caps, and backend shared libraries, so guessing `'cpu'` would hide misconfiguration and violate the no-guessing contract.

## Prerequisites

- Python 3 standard library only (`python3`) and a local repository checkout containing `Module04/07.QualcommQNN.md`.

## Exact Invocations and Expected Outputs

### 1. Run the scenario assessment and executable checks (exit code `0`)

```bash
python3 Module04/applied-labs/r04-t048/example.py --assess
```

Expected key fields:
- `"hardware_independent": true`, `"lesson_file": "Module04/07.QualcommQNN.md"`
- `"all_checks_passed": true`
- Three questions (`Q1`, `Q2`, `Q3`) each with `"check_passed": true`

### 2. Single-fixture check (exit code `0` on compatible, `2` on mismatch/missing)

```bash
python3 Module04/applied-labs/r04-t048/example.py --fixture path/to/manifest.json
```

### 3. Automated test check (non-zero exit on failure)

```bash
python3 -m unittest discover -s Module04/applied-labs/r04-t048 -p "test_*.py" -v
```
