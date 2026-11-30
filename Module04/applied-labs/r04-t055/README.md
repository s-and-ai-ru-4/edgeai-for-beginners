# R04-T055: Platform-Compatibility Preflight

**Task:** R04-T055 (4 of 5) — manifest-driven lesson extension
**Lesson extended:** [Module04/07.QualcommQNN.md](../../07.QualcommQNN.md), Section 7 - Qualcomm QNN (Qualcomm Neural Network) Optimization Suite
**Student:** Rehan Hussain (2601010282)

## Why this is here

Section 7 walks through compiling a model library for a specific
target, e.g. in "Step 2: Multi-Backend Optimization":

```bash
qnn-model-lib-generator \
    -c model_quantized.cpp \
    -b model_quantized.bin \
    -t aarch64-android \
    -l model_optimized \
    -o model_optimized.so \
    --target_backends htp,gpu,cpu
```

That command bakes in a target triple (`aarch64-android`: architecture
`aarch64`, OS `android`) and a required backend set (`htp`, `gpu`,
`cpu`). Before a deployment pipeline tries to load that compiled
library on a device, it is useful to check — in software, before
touching any hardware — whether the device's declared platform
actually matches what the library was built for.

This lab implements exactly that preflight check, reading its
requirements straight from the lesson's own Step 2 command (encoded as
`LESSON_MOBILE_REQUIREMENT` in `example.py`).

### Status: TESTED, REAL EXECUTION

Everything in this lab runs today, with the Python standard library
only — no network access, no real Qualcomm SDK or hardware, and no
probing of the machine the checker happens to run on. Device profiles
are plain data (`DeviceProfile`), supplied by the caller or test —
never inferred from `platform.machine()` or similar. This keeps the
checker fully independent of real hardware, and it makes no claim
about actual QNN performance or the speedups quoted elsewhere in the
lesson.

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
from example import LESSON_MOBILE_REQUIREMENT, DeviceProfile, check_platform_compatibility

matching = DeviceProfile(
    operating_system="android",
    architecture="aarch64",
    available_backends=frozenset({"htp", "gpu", "cpu"}),
)
check_platform_compatibility(LESSON_MOBILE_REQUIREMENT, matching)
# CompatibilityResult(compatible=True, mismatched_field=None, missing_backends=frozenset())

changed_arch = DeviceProfile(
    operating_system="android",
    architecture="x86_64",
    available_backends=frozenset({"htp", "gpu", "cpu"}),
)
check_platform_compatibility(LESSON_MOBILE_REQUIREMENT, changed_arch)
# CompatibilityResult(compatible=False, mismatched_field='architecture', missing_backends=frozenset())

missing_backend = DeviceProfile(
    operating_system="android",
    architecture="aarch64",
    available_backends=frozenset({"htp"}),
)
check_platform_compatibility(LESSON_MOBILE_REQUIREMENT, missing_backend)
# CompatibilityResult(compatible=False, mismatched_field='required_backends', missing_backends=frozenset({'gpu', 'cpu'}))
```

## Normal, boundary, and failure scenarios

| Scenario | Device profile | Expected result |
|---|---|---|
| Normal | Matches the lesson fixture exactly | `compatible=True` |
| Normal | Extra backends beyond what's required | Still `compatible=True` |
| Boundary | Architecture changed (`x86_64` instead of `aarch64`) | Fails; `mismatched_field="architecture"` |
| Boundary | Operating system changed (`linux` instead of `android`) | Fails; `mismatched_field="operating_system"` |
| Failure | One required backend missing (`gpu`) | Fails; `missing_backends=={"gpu"}`, reported precisely |
| Failure | All required backends missing | Fails; all three (`htp`, `gpu`, `cpu`) reported, none assumed present |
| Failure | OS wrong *and* no backends | Stops at `operating_system`; does not also guess at backends |

## Files

- `example.py` — `PlatformRequirement`, `DeviceProfile`,
  `CompatibilityResult`, `LESSON_MOBILE_REQUIREMENT` (read from the
  lesson's Step 2 build command), `check_platform_compatibility`, and a
  runnable demo (`python3 example.py`).
- `test_example.py` — 8 unit tests covering normal, boundary, and
  failure scenarios.

## Running the checks

From the repository root:

```bash
python3 -m unittest discover -s Module04/applied-labs/r04-t055
```

All 8 tests pass and the command exits `0`. `test_a_wrong_compatible_flag_would_fail`
documents, via its docstring and `assertFalse`, the kind of wrong
result (treating a backend-less device as compatible) that would make
other tests fail; a manual check confirms a genuinely wrong
expectation does make `python3 -m unittest` exit non-zero.
