# Evidence: R04-T054 — Model-Manifest Selection (Offline Service Adapter)

- **Task:** R04-T054 (3 of 5), offline-adapter lesson extension for
  `Module02/05.mumodel.md`, Section 5.
- **Branch:** `R04-T054`
- **Deliverables added:**
  - `Module02/applied-labs/r04-t054/example.py` — `ModelManifestEntry`,
    `ModelManifestProvider` (callable interface for the external
    dependency), `LocalSyntheticManifestAdapter` (deterministic local
    adapter), `select_eligible_models`.
  - `Module02/applied-labs/r04-t054/test_example.py` — 12 tests:
    normal (fixture selection + exclusion reason), boundary (RAM/context
    exactly at the limit, empty manifest), failure (nonpositive budget
    or context rejected, a second `_FailingManifestAdapter` simulating
    a real-service outage propagates its error), and interface
    substitution (a third, independent adapter also works).
  - `Module02/applied-labs/r04-t054/README.md` — scope, interface
    design, "what the mock does not establish" section, fixture,
    invocation, expected output, and the scenario table.
  - Linked section added to `Module02/05.mumodel.md` ("Applied Lab:
    Model-Manifest Selection — Offline Service Adapter"), labeled
    **TESTED, REAL EXECUTION**.
- **Expected-result checks confirmed:**
  - Fixture A (4GB RAM, 2048 context) + Fixture B (8GB RAM, 4096
    context), with a 6GB RAM budget and 1024 requested context ->
    only Fixture A admitted; Fixture B excluded with RAM reason.
  - RAM budget `0` or negative raises `ValueError`.
  - Requested context `0` raises `ValueError`.
  - A failing manifest provider's exception propagates (not swallowed).
- **Verification:** `python3 -m unittest discover -s Module02/applied-labs/r04-t054 -p "test_*.py"`
  run in a fresh process from the repo root — see `test-output.txt`
  (12/12 tests pass, exit code 0).
- **Demo run:** `python3 Module02/applied-labs/r04-t054/example.py` —
  see `demo-output.txt`.
- **Deliberately wrong result check:** manually ran a one-off test
  asserting both fixtures are eligible under the 6GB budget; it failed
  with an `AssertionError` and the process exited with code 1,
  confirming the checks are sensitive to a wrong implementation.
- **No external services, credentials, network access, or hardware
  used** — standard library only, fully offline.
- **Note for upstream PR:** keep `work/R04-T054/` out of the upstream
  PR per the task's instructions; this evidence is for the
  organisation-fork submission only.
