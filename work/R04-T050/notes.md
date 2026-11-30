# Evidence: R04-T050 — Platform-Compatibility Preflight (Boundary-Case)

- **Task:** R04-T050 (5 of 5), manifest-driven, boundary-case lesson
  extension for `Module01/04.EdgeDeployment.md`, Section 4.
- **Branch:** `R04-T050`
- **Deliverables added:**
  - `Module01/applied-labs/r04-t050/example.py` —
    `PlatformRequirement`, `DeviceProfile`, `CompatibilityResult`,
    `LESSON_WINDOWS_NPU_REQUIREMENT` (read directly from the lesson's
    "Windows AI PCs" -> "Qualcomm Snapdragon X Elite/Plus" subsection:
    os="windows", architecture="snapdragon_x_elite",
    backends={"npu","cpu","gpu"} from Hexagon NPU/Oryon CPU/Adreno
    GPU), `check_platform_compatibility`.
  - `Module01/applied-labs/r04-t050/test_example.py` — 8 tests:
    normal (matching fixture compatible, extra backends don't
    matter), boundary (changed architecture using the lesson's own
    "Intel Core Ultra" platform, changed OS), missing capability
    (one or all backends missing reported precisely, OS mismatch
    takes priority over backend guessing).
  - `Module01/applied-labs/r04-t050/README.md` — records the exact
    lesson requirement used (table with source lines), fixture,
    invocation, expected output, and the scenario table.
  - Linked section added to `Module01/04.EdgeDeployment.md` ("Applied
    Lab: Platform-Compatibility Preflight"), labeled **TESTED, REAL
    EXECUTION**.
- **Exact lesson requirement recorded:** operating_system="windows",
  architecture="snapdragon_x_elite", required_backends={"npu","cpu","gpu"},
  sourced from the "### Windows AI PCs" / "#### Qualcomm Snapdragon X
  Elite/Plus" subsection (Hexagon NPU, Qualcomm Oryon CPU, Adreno GPU).
- **Expected-result checks confirmed:**
  - Matching fixture -> compatible (pass).
  - Changed architecture (`intel_core_ultra`, also named in the same
    lesson subsection) -> fails, `mismatched_field="architecture"`.
  - Missing capability (`gpu` absent) -> reported precisely in
    `missing_backends == {"gpu"}`, never assumed present.
- **Verification:** `python3 -m unittest discover -s Module01/applied-labs/r04-t050 -p "test_*.py"`
  run in a fresh process from the repo root — see `test-output.txt`
  (8/8 tests pass, exit code 0).
- **Demo run:** `python3 Module01/applied-labs/r04-t050/example.py` —
  see `demo-output.txt`.
- **Deliberately wrong result check:** manually ran a one-off test
  asserting a device with the wrong architecture is still compatible;
  it failed with `AssertionError: False is not true` and the process
  exited with code 1, confirming the checks are sensitive to a wrong
  implementation.
- **No external services, credentials, network access, or real
  hardware used** — standard library only, fully independent of real
  hardware (no `platform.machine()` or device probing). No unsupported
  claims about hardware performance; TOPS/power figures from the
  lesson are not used or reproduced.
- **Note for upstream PR:** keep `work/R04-T050/` out of the upstream
  PR per the task's instructions; this evidence is for the
  organisation-fork submission only.
