# R04-T056 Validation Evidence

- **Student:** Bhavya Nayal (`2601010095`)
- **Task ID:** `R04-T056`
- **Module:** `Module03/02.DeployingSLMinLocalEnv.md`
- **Branch:** `student/2601010095/R04-T056`

## Tool Versions
- Python: `Python 3.9.6`
- Git: `git version 2.54.0 (Apple Git-157)`
- OS: Darwin / macOS

## Scenario Checks

| Scenario | Input Command / Fixture | Expected Behavior | Actual Behavior | Result |
| :--- | :--- | :--- | :--- | :--- |
| Complete Fixture | `--config '{"model_path": "./models/phi4-mini.gguf", "runtime_port": 8080, "api_key": "secret_demo"}' --required-execs python3 --required-fields model_path runtime_port` | Status `pass`, `api_key` redacted, exit 0 | Status `pass`, `api_key` redacted to `***REDACTED***`, exit 0 | MATCH |
| Missing Executable | `--config '{"model_path": "./models/phi4-mini.gguf", "runtime_port": 8080}' --required-execs missing_runtime_binary` | Status `failure`, `failure_type: "missing_executable"`, actionable error, exit 2 | Status `failure`, actionable message with missing binary, exit 2 | MATCH |
| Absent Config Field | `--config '{"runtime_port": 8080}' --required-fields model_path runtime_port` | Status `failure`, `failure_type: "missing_config_field"`, actionable error, exit 2 | Status `failure`, missing `model_path` reported, exit 2 | MATCH |
| Failure & Recovery Demo | `--demo-recovery` | Step 1 fails actionably on missing field; Step 2 recovers cleanly with valid config | Step 1 fails with `missing_config_field`, Step 2 passes with `recovered: true`, exit 0 | MATCH |

## Automated Unit Tests
Command:
```bash
python3 -m unittest discover -s Module03/applied-labs/r04-t056 -p "test_*.py" -v
```
Result: 6 tests run, 6 passed, exit 0.

## Negative Control Check
A deliberate mutation asserting `status == "DELIBERATELY_WRONG_EXPECTATION"` was executed against the test runner.
Result: The test failed as expected with `AssertionError: 'pass' != 'DELIBERATELY_WRONG_EXPECTATION'` and exited non-zero with exit code 1 (recorded in `negative_control.txt`).
