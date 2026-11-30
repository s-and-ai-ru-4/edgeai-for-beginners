# Applied Lab R04-T047: Apple MLX Platform-Compatibility Preflight (Failure and Recovery)

Extends [Module04/05.AppleMLX.md](../../05.AppleMLX.md) (*Section 4 : Apple MLX Framework Deep Dive*) with a manifest-driven, hardware-independent platform preflight checker and a documented failure-then-recovery workflow.

## How This Illustrates the Lesson (and Scope Limits)

`Module04/05.AppleMLX.md` specifies these platform rules under *System Requirements* (lines 53-56) and *Troubleshooting* (lines 631-635):
- **OS**: `macOS 13.0+`
- **Architecture**: `Apple Silicon` (`Native ARM environment`, `platform.processor()` outputs `'arm'`, not `'i386'` under Rosetta)
- **Backend**: Apple MLX (`mlx-lm` / Apple Silicon unified memory architecture)
- **Explicit unknowns**: chip generation (`M1`-`M4` vs future chips), Metal GPU core count, and optional macOS 15+ `iogpu.wired_limit_mb` limits are not fixed gates in System Requirements.

`example.py` reads these exact rules from `Module04/05.AppleMLX.md`, records the source line numbers and verbatim text in every output, and checks target-platform fixtures **without inspecting the host machine** (`platform.system()` / `platform.machine()` / `platform.processor()` are never called).

### Where Simplifications Stop (Explicit Simulation Boundaries)
- Evaluates declarative JSON target manifests rather than executing `mlx-lm` or loading model weights.
- Does not probe real macOS hardware, download models, or claim real-world inference throughput or model accuracy.

## Failure and Recovery Focus

Running `--sequence` executes three manifests in order:
1. **Documented missing-data case (`step_1_missing_backend`)**: `{"os": "macOS", "os_version": "14.5", "architecture": "arm64"}` omits `backend`. The checker fails with `MISSING_CAPABILITY` (`missing_fields: ["backend"]`) and refuses to guess `"mlx"`.
2. **Documented invalid-architecture case (`step_2_rosetta_architecture`)**: `{"os": "macOS", "os_version": "14.5", "architecture": "i386", "backend": "mlx"}` fails with `PLATFORM_MISMATCH` (`mismatched_fields: ["architecture"]`), explaining that `'i386'` indicates x86 Python under Rosetta.
3. **Recovery on the next valid input (`step_3_recovered_valid_apple_silicon`)**: `{"os": "macOS", "os_version": "14.5", "architecture": "arm64", "backend": "mlx"}` passes cleanly (`status: "pass"`, `compatible: true`), proving stateless recovery without carry-over failure state.

## Prerequisites

- Python 3 standard library only (`python3`) and a local repository checkout containing `Module04/05.AppleMLX.md`.

## Exact Invocations and Expected Outputs

### 1. Failure-and-recovery sequence (exit code `0`)

```bash
python3 Module04/applied-labs/r04-t047/example.py --sequence
```

Expected key fields:
- `"hardware_independent": true`
- `"lesson_file": "Module04/05.AppleMLX.md"`
- `"saw_documented_failure": true`
- `"recovered_on_valid_input": true`
- Step 1: `"status": "fail"`, `"missing_fields": ["backend"]`
- Step 2: `"status": "fail"`, `"mismatched_fields": ["architecture"]`
- Step 3: `"status": "pass"`, `"compatible": true`

### 2. Single-fixture check (exit code `0` on compatible, `2` on mismatch/missing)

```bash
python3 Module04/applied-labs/r04-t047/example.py --fixture path/to/manifest.json
```

### 3. Automated test check (non-zero exit on failure)

```bash
python3 -m unittest discover -s Module04/applied-labs/r04-t047 -p "test_*.py" -v
```
