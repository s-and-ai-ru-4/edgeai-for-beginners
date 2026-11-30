# Evidence: R04-T053 — Quantization Error Budget (Compare Two Approaches)

- **Task:** R04-T053 (2 of 5), compare-two-approaches lesson extension
  for `Module02/04.BitNETFamily.md`, Section 4.
- **Branch:** `R04-T053`
- **Deliverables added:**
  - `Module02/applied-labs/r04-t053/example.py` — `quantize_int8`,
    `dequantize_int8`, `independent_round_half_away_from_zero` (the
    independent cross-check), `compare_quantizers`.
  - `Module02/applied-labs/r04-t053/test_example.py` — 13 tests:
    normal (fixture quantize + exact reconstruct), boundary (clip at
    127/-127, exact-at-max 12.7), failure (nonpositive scale rejected
    on both quantize and dequantize), and comparison (direct vs.
    independent calculation agree on identical inputs).
  - `Module02/applied-labs/r04-t053/README.md` — scope, fixture,
    invocation, expected output, simulation/mock labeling, and the
    normal/boundary/failure scenario table.
  - Linked section added to `Module02/04.BitNETFamily.md` ("Applied
    Lab: Quantization Error Budget — Compare Two Approaches"), labeled
    **TESTED, REAL EXECUTION** to distinguish it from the lesson's
    untested hardware/cloud code samples.
- **Expected-result checks confirmed:**
  - `[-1, 0, 1]` at scale `0.1` -> `[-10, 0, 10]`, reconstructs exactly
    to `[-1.0, 0.0, 1.0]`.
  - `20` at scale `0.1` clips to `127`.
  - Scale `0.0` or negative raises `ValueError` on both quantize and
    dequantize.
- **Verification:** `python3 -m unittest discover -s Module02/applied-labs/r04-t053 -p "test_*.py"`
  run in a fresh process from the repo root — see `test-output.txt`
  (13/13 tests pass, exit code 0).
- **Demo run:** `python3 Module02/applied-labs/r04-t053/example.py` —
  see `demo-output.txt`.
- **Deliberately wrong result check:** manually ran a one-off test
  asserting `quantize_int8(20, 0.1) == 999`; it failed with
  `AssertionError: 127 != 999` and the process exited with code 1,
  confirming the checks are sensitive to a wrong implementation.
- **No external services, credentials, or hardware used** — standard
  library only.
- **Note for later upstream branches:** remove `work/R04-T053/` before
  merging further upstream, per the task's cleanup instruction.
