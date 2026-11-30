# Evidence: R04-T055 — Platform-Compatibility Preflight

- **Task:** R04-T055 (4 of 5), manifest-driven lesson extension for
  `Module04/07.QualcommQNN.md`, Section 7.
- **Branch:** `R04-T055`
- **Deliverables added:**
  - `Module04/applied-labs/r04-t055/example.py` —
    `PlatformRequirement`, `DeviceProfile`, `CompatibilityResult`,
    `LESSON_MOBILE_REQUIREMENT` (read directly from the lesson's Step 2
    `qnn-model-lib-generator -t aarch64-android ... --target_backends
    htp,gpu,cpu` command), `check_platform_compatibility`.
  - `Module04/applied-labs/r04-t055/test_example.py` — 8 tests: normal
    (matching fixture compatible, extra backends don't matter),
    boundary (changed architecture/OS fails and names the field),
    failure (missing backends reported precisely, OS mismatch takes
    priority over backend guessing).
  - `Module04/applied-labs/r04-t055/README.md` — scope, how the
    requirement is read from the lesson, fixture, invocation, expected
    output, and the scenario table.
  - Linked section added to `Module04/07.QualcommQNN.md` ("Applied
    Lab: Platform-Compatibility Preflight"), labeled **TESTED, REAL
    EXECUTION**, explicitly noting the checker never probes the
    machine it runs on.
- **Expected-result checks confirmed:**
  - Matching fixture (os=android, arch=aarch64, backends={htp,gpu,cpu})
    -> compatible.
  - Changed architecture (x86_64) -> fails, `mismatched_field="architecture"`.
  - Missing backend(s) -> reported precisely in `missing_backends`
    (e.g. `{"gpu"}` for one missing, all three for none present), never
    assumed present.
- **Verification:** `python3 -m unittest discover -s Module04/applied-labs/r04-t055`
  run in a fresh process from the repo root — see `test-output.txt`
  (8/8 tests pass, exit code 0).
- **Demo run:** `python3 Module04/applied-labs/r04-t055/example.py` —
  see `demo-output.txt`.
- **Deliberately wrong result check:** manually ran a one-off test
  asserting a device with the wrong architecture is still compatible;
  it failed with `AssertionError: False is not true` and the process
  exited with code 1, confirming the checks are sensitive to a wrong
  implementation.
- **No external services, credentials, network access, or real
  hardware used** — standard library only, fully independent of real
  hardware (no `platform.machine()` or device probing).
- **Note for upstream PR:** keep `work/R04-T055/` out of the upstream
  PR per the task's instructions; this evidence is for the
  organisation-fork submission only.
