# R04-T057 Validation Evidence

- **Student:** Bhavya Nayal (`2601010095`)
- **Task ID:** `R04-T057`
- **Module:** `Module02/03.GemmaFamily.md`
- **Branch:** `student/2601010095/R04-T057`

## Tool Versions
- Python: `Python 3.9.6`
- Git: `git version 2.54.0 (Apple Git-157)`
- OS: Darwin / macOS

## Scenario Checks

| Scenario | Input Command / Fixture | Expected Behavior | Actual Behavior | Result |
| :--- | :--- | :--- | :--- | :--- |
| Core Contract (RAM 6GB, Ctx 1024) | `--ram-budget 6.0 --context 1024` | Fixture A admitted (RAM 4 <= 6, ctx 2048 >= 1024); Fixture B excluded (RAM 8 > 6); exit 0 | Matched: Admitted `["Fixture-A"]`, excluded `["Fixture-B"]`, exit 0 | MATCH |
| Context Boundary (RAM 6GB, Ctx 3000) | `--ram-budget 6.0 --context 3000` | 0 models admitted; Fixture A fails context check; Fixture B fails RAM check; exit 0 | Matched: 0 admitted, 2 excluded with explicit reasons, exit 0 | MATCH |
| Expanded Budget (RAM 16GB, Ctx 2048) | `--ram-budget 16.0 --context 2048` | Both Fixture A and B admitted; exit 0 | Matched: 2 admitted (`Fixture-A` and `Fixture-B`), 0 excluded, exit 0 | MATCH |
| Worked Explanation | `--ram-budget 6.0 --context 1024 --explain` | Prints step-by-step reasoning breakdown followed by structured JSON; exit 0 | Matched: Step-by-step trace printed cleanly, exit 0 | MATCH |

## Automated Regression Tests
Command:
```bash
python3 -m unittest discover -s Module02/applied-labs/r04-t057 -p "test_*.py" -v
```
Result: 6 tests run, 6 passed, exit 0.

## Negative Control Check
A deliberate mutation asserting `admitted_count == 9999` was executed against the test runner.
Result: The test failed as expected with `AssertionError: 1 != 9999` and exited non-zero with exit code 1 (recorded in `negative_control.txt`).
