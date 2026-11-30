# R04-T060 Validation Evidence

- **Student:** Bhavya Nayal (`2601010095`)
- **Task ID:** `R04-T060`
- **Module:** `Module02/01.PhiFamily.md`
- **Branch:** `student/2601010095/R04-T060`

## Tool Versions
- Python: `Python 3.9.6`
- Git: `git version 2.54.0 (Apple Git-157)`
- OS: Darwin / macOS

## Scenario Checks

| Scenario | Input Command / Fixture | Expected Behavior | Actual Behavior | Result |
| :--- | :--- | :--- | :--- | :--- |
| Core Selection (RAM 6GB, Ctx 1024) | `--ram-budget 6.0 --context 1024` | Fixture A admitted; Fixture B excluded (RAM 8 > 6); exit 0 | Matched: Admitted `["Fixture-A"]`, excluded `["Fixture-B"]`, exit 0 | MATCH |
| Boundary Equality (RAM 4GB, Ctx 1024) | `--ram-budget 4.0 --context 1024` | Fixture A admitted under inclusive equality (`4 <= 4.0`); exit 0 | Matched: Admitted `["Fixture-A"]`, exit 0 | MATCH |
| Orthogonal Failures (RAM 6GB, Ctx 4096) | `--ram-budget 6.0 --context 4096` | 0 models admitted; Fixture A fails context check; Fixture B fails RAM check; exit 0 | Matched: 0 admitted, 2 excluded with independent failure diagnostics, exit 0 | MATCH |
| Applied Questions Flag | `--questions` | Outputs 3 applied questions, rationales, and executable checks; exit 0 | Matched: Formatted JSON with 3 questions, exit 0 | MATCH |

## Automated Unit Tests
Command:
```bash
python3 -m unittest discover -s Module02/applied-labs/r04-t060 -p "test_*.py" -v
```
Result: 5 tests run, 5 passed, exit 0.

## Negative Control Check
A deliberate mutation asserting `admitted_count == 5555` was executed against the test runner.
Result: The test failed as expected with `AssertionError: 1 != 5555` and exited non-zero with exit code 1 (recorded in `negative_control.txt`).
