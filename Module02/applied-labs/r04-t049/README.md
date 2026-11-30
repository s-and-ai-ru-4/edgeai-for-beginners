# Applied Lab R04-T049: Phi-Silica Platform-Compatibility Preflight & Evaluation Experiment

Extends [Module02/06.phisilica.md](../../06.phisilica.md) (*Section 6: Phi-Silica - Optimized On-Device Language Models*) with a manifest-driven, hardware-independent platform preflight checker and a three-configuration evaluation experiment.

## How This Illustrates the Lesson (and Scope Limits)

`Module02/06.phisilica.md` specifies these platform requirements across lines 35, 51, 54, 78-80, and 243:
- **OS**: `Windows 11` (`Windows 11 Integration`, `Windows 11 Copilot+ PCs`)
- **Architecture**: `Copilot+ PC NPU` (`NPU-First Architecture`, `Windows Copilot+ PC with NPU hardware`)
- **Backend**: `Windows ML Runtime` / `DirectML Acceleration` / `WinRT API Access`
- **Explicit unknowns**: the lesson text does not specify a required CPU ISA (`arm64` vs. `x86_64`), minimum Windows 11 build number, numeric NPU TOPS floor, or minimum RAM GB.

`example.py` parses these exact rules from `Module02/06.phisilica.md`, records the line numbers and verbatim quotes in every report, and evaluates target-platform fixtures **without probing the host OS, CPU, or WinRT/NPU hardware**.

### Where Simplifications Stop (Explicit Simulation Boundaries)
- Evaluates declarative JSON target manifests only; does not load Phi-Silica, invoke Windows App SDK / WinRT APIs, or access real Copilot+ PC hardware.
- Makes **no claims** about real-world Phi-Silica model accuracy, 650 tokens/s throughput, or 1.5W power numbers.

## Evaluation Experiment: Three Controlled Configurations

Running `--experiment` evaluates the same 8-manifest labeled suite under three controlled policy configurations:

| Configuration | Alias Normalization | Unknown Audit | Core Contract Correctness | Field Checks | Unknowns Surfaced | Observed Trade-off |
|---|---|---|---|---|---|---|
| `config_1_canonical_strict` | `false` | `false` | `7/8` (`0.875`) | `24` | `0` | Lowest checks and enforces strict lowercase canonical tokens, rejecting benign `"Windows 11"`/`"NPU"`/`"DirectML"` formatting aliases. |
| `config_2_normalized_core` | `true` | `false` | `8/8` (`1.000`) | `24` | `0` | Achieves full core contract correctness with minimal checks (`24`), but omits disclosure of unspecified lesson unknowns. |
| `config_3_normalized_with_unknown_audit` | `true` | `true` | `8/8` (`1.000`) | `56` | `32` | Preserves `8/8` correctness and surfaces unspecified `cpu_isa`, `os_build`, `npu_tops`, and `ram_gb` fields, at the cost of `2.33x` more field inspections and larger output payloads. |

All metrics measure deterministic preflight contract decisions and inspection overhead on synthetic manifests—not model accuracy or runtime latency.

## Prerequisites

- Python 3 standard library only (`python3`) and a local repository checkout containing `Module02/06.phisilica.md`.

## Exact Invocations and Expected Outputs

### 1. Run the controlled three-configuration experiment (exit code `0`)

```bash
python3 Module02/applied-labs/r04-t049/example.py --experiment
```

Expected key fields:
- `"hardware_independent": true`, `"lesson_file": "Module02/06.phisilica.md"`
- `"configurations"` with 3 entries (`config_1_canonical_strict`: `0.875`, `config_2_normalized_core`: `1.0`, `config_3_normalized_with_unknown_audit`: `1.0`)

### 2. Single-fixture check (exit code `0` on compatible, `2` on mismatch/missing)

```bash
python3 Module02/applied-labs/r04-t049/example.py --fixture path/to/manifest.json
```

### 3. Automated test check (non-zero exit on failure)

```bash
python3 -m unittest discover -s Module02/applied-labs/r04-t049 -p "test_*.py" -v
```
