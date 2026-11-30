# R04-T050: Platform-Compatibility Preflight — Boundary-Case Extension

**Task:** R04-T050 (5 of 5) — manifest-driven, boundary-case lesson extension
**Lesson extended:** [Module01/04.EdgeDeployment.md](../../04.EdgeDeployment.md), Section 4 - Edge AI Deployment Hardware Platforms
**Student:** Rehan Hussain (2601010282)

## Why this is here

The lesson's "Windows AI PCs" subsection names several concrete Windows
Copilot+ PC platforms and their processing units. The
"Qualcomm Snapdragon X Elite/Plus" entry states:

> "The first generation of Windows Copilot+ PCs feature:
> - Hexagon NPU with 45+ TOPS of AI performance
> - Qualcomm Oryon CPU with up to 12 cores
> - Adreno GPU for graphics and additional AI acceleration"

That is a concrete, named platform requirement: operating system
"windows" (from the section heading and "Windows Copilot+ PCs"),
architecture/platform name "snapdragon_x_elite" (the lesson's own
platform name — not an instruction-set-architecture string the lesson
never states), and three required backends: NPU, CPU, GPU. This lab
encodes that **exact** requirement as `LESSON_WINDOWS_NPU_REQUIREMENT`
in `example.py`, and checks device profiles against it before assuming
a device can run a model package built for that platform.

### Exact lesson requirement used (recorded)

| Field | Value | Source line in the lesson |
|---|---|---|
| `operating_system` | `"windows"` | `### Windows AI PCs` heading |
| `architecture` | `"snapdragon_x_elite"` | `#### Qualcomm Snapdragon X Elite/Plus` heading |
| `required_backends` | `{"npu", "cpu", "gpu"}` | "Hexagon **NPU**...", "Qualcomm Oryon **CPU**...", "Adreno **GPU**..." under that heading |

The "changed architecture" boundary case reuses another platform named
in the very same subsection, `#### Intel Core Ultra (Meteor Lake and
beyond)`, so that fixture is also drawn directly from the lesson rather
than invented.

### Status: TESTED, REAL EXECUTION

Everything in this lab runs today, with the Python standard library
only — no network access, no real edge hardware, and no probing of
the machine the checker happens to run on. Device profiles are plain
data (`DeviceProfile`), supplied by the caller or test. This makes no
claim about real hardware performance — the TOPS figures, power
envelopes, and similar numbers quoted elsewhere in the lesson are not
used or reproduced here.

## What's implemented

`check_platform_compatibility(requirement, device)` in
[`example.py`](./example.py) compares a `DeviceProfile` against a
`PlatformRequirement` in order:

1. **Operating system** must match exactly — mismatch is reported as
   `mismatched_field="operating_system"`, and the check stops there.
2. **Architecture** must match exactly — mismatch is reported as
   `mismatched_field="architecture"`.
3. **Required backends** must all be present in the device's
   `available_backends` — any missing ones are reported explicitly in
   `missing_backends`, never assumed to be present.

### Fixture, invocation, and expected output

```python
from example import LESSON_WINDOWS_NPU_REQUIREMENT, DeviceProfile, check_platform_compatibility

matching = DeviceProfile(
    operating_system="windows",
    architecture="snapdragon_x_elite",
    available_backends=frozenset({"npu", "cpu", "gpu"}),
)
check_platform_compatibility(LESSON_WINDOWS_NPU_REQUIREMENT, matching)
# CompatibilityResult(compatible=True, mismatched_field=None, missing_backends=frozenset())

changed_architecture = DeviceProfile(
    operating_system="windows",
    architecture="intel_core_ultra",  # also named in the same lesson subsection
    available_backends=frozenset({"npu", "cpu", "gpu"}),
)
check_platform_compatibility(LESSON_WINDOWS_NPU_REQUIREMENT, changed_architecture)
# CompatibilityResult(compatible=False, mismatched_field='architecture', missing_backends=frozenset())

missing_capability = DeviceProfile(
    operating_system="windows",
    architecture="snapdragon_x_elite",
    available_backends=frozenset({"npu", "cpu"}),  # gpu missing
)
check_platform_compatibility(LESSON_WINDOWS_NPU_REQUIREMENT, missing_capability)
# CompatibilityResult(compatible=False, mismatched_field='required_backends', missing_backends=frozenset({'gpu'}))
```

## Fixture outcomes (as specified by the task)

| Scenario | Device profile | Expected result |
|---|---|---|
| Matching fixture | Matches the lesson's Snapdragon X Elite requirement exactly | **Pass** — `compatible=True` |
| Changed architecture | `architecture="intel_core_ultra"` (another lesson-named platform) instead of `"snapdragon_x_elite"` | **Fail**, naming the field — `mismatched_field="architecture"` |
| Missing capability | `gpu` absent from `available_backends` | **Reported, not guessed** — `missing_backends == {"gpu"}` |

Additional boundary/failure coverage:

| Scenario | Device profile | Expected result |
|---|---|---|
| Extra backends | More backends than required (e.g. `dsp` added) | Still `compatible=True` |
| Changed operating system | `operating_system="linux"` | Fails; `mismatched_field="operating_system"` |
| All backends missing | `available_backends=frozenset()` | All three (`npu`, `cpu`, `gpu`) reported, none assumed present |
| OS wrong *and* no backends | — | Stops at `operating_system`; does not also guess at backends |

## Files

- `example.py` — `PlatformRequirement`, `DeviceProfile`,
  `CompatibilityResult`, `LESSON_WINDOWS_NPU_REQUIREMENT` (the exact
  requirement recorded above), `check_platform_compatibility`, and a
  runnable demo (`python3 example.py`).
- `test_example.py` — 8 unit tests covering normal, boundary, and
  missing-capability scenarios.

## Running the checks

From the repository root:

```bash
python3 -m unittest discover -s Module01/applied-labs/r04-t050 -p "test_*.py"
```

All 8 tests pass and the command exits `0`. `test_a_wrong_compatible_flag_would_fail`
documents, via its docstring and `assertFalse`, the kind of wrong
result (treating a backend-less device as compatible) that would make
other tests fail; a manual check confirms a genuinely wrong
expectation does make `python3 -m unittest` exit non-zero.
