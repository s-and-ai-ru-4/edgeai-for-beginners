# R04-T058 Validation Evidence

- **Student:** Bhavya Nayal (`2601010095`)
- **Task ID:** `R04-T058`
- **Module:** `Module03/02.DeployingSLMinLocalEnv.md`
- **Branch:** `student/2601010095/R04-T058`

## Tool Versions
- Python: `Python 3.9.6`
- Git: `git version 2.54.0 (Apple Git-157)`
- OS: Darwin / macOS

## Scenario Checks

| Scenario | Input Command / Fixture | Expected Behavior | Actual Behavior | Result |
| :--- | :--- | :--- | :--- | :--- |
| Complete Fixture Pass | `--config '{"model_path": "./models/phi4-mini.gguf", "runtime_port": 8080, "api_key": "secret_demo"}' --required-execs python3 --required-fields model_path runtime_port` | 3 passing steps logged in state_trace; invariant verified; exit 0 | Matched: 3 steps passed; invariant holds: true; exit 0 | MATCH |
| Missing Executable Trace | `--config '{"model_path": "./models/phi4-mini.gguf", "runtime_port": 8080}' --required-execs missing_runtime_tool` | Step 1 fails in state_trace; final status failure; failure_type: missing_executable; invariant verified; exit 2 | Matched: Step 1 failed; failure_type matched; invariant holds: true; exit 2 | MATCH |
| Missing Field Trace | `--config '{"runtime_port": 8080}' --required-fields model_path runtime_port` | Step 1 passes, Step 2 fails in state_trace; final status failure; failure_type: missing_config_field; invariant verified; exit 2 | Matched: Step 1 pass, Step 2 fail; failure_type matched; invariant holds: true; exit 2 | MATCH |

## Automated Unit & Invariant Tests
Command:
```bash
python3 -m unittest discover -s Module03/applied-labs/r04-t058 -p "test_*.py" -v
```
Result: 6 tests run, 6 passed, exit 0.

## Negative Control Check
A deliberate mutation asserting `status == "DELIBERATELY_MUTATED_FAIL"` was executed against the test runner.
Result: The test failed as expected with `AssertionError: 'pass' != 'DELIBERATELY_MUTATED_FAIL'` and exited non-zero with exit code 1 (recorded in `negative_control.txt`).
