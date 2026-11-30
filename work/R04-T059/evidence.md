# R04-T059 Validation Evidence

- **Student:** Bhavya Nayal (`2601010095`)
- **Task ID:** `R04-T059`
- **Module:** `Module06/01.IntroduceAgent.md`
- **Branch:** `student/2601010095/R04-T059`

## Tool Versions
- Python: `Python 3.9.6`
- Git: `git version 2.54.0 (Apple Git-157)`
- OS: Darwin / macOS

## Scenario Checks

| Scenario | Input Command / Fixture | Expected Behavior | Actual Behavior | Result |
| :--- | :--- | :--- | :--- | :--- |
| Negotiated Dispatch (`tools`) | `--client-caps tools resources --server-caps tools prompts --call tools` | Status `dispatched`, `dispatched: true`, exit 0 | Matched: `tools` dispatched successfully, exit 0 | MATCH |
| Pre-Dispatch Rejection (`resources`) | `--client-caps tools resources --server-caps tools prompts --call resources` | Status `rejected`, `dispatched: false`, actionable error, exit 2 | Matched: `resources` rejected before dispatch, exit 2 | MATCH |
| Controlled Evaluation Experiment | `--experiment` | Evaluates 3 configurations; reports 100% gating precision, negotiation latency, and trade-off analysis; exit 0 | Matched: 3 configurations evaluated with 100% accuracy, exit 0 | MATCH |

## Automated Unit Tests
Command:
```bash
python3 -m unittest discover -s Module06/applied-labs/r04-t059 -p "test_*.py" -v
```
Result: 5 tests run, 5 passed, exit 0.

## Negative Control Check
A deliberate mutation asserting `negotiated == {"WRONG_MUTATION"}` was executed against the test runner.
Result: The test failed as expected with `AssertionError: Items in the first set but not the second: 'tools'` and exited non-zero with exit code 1 (recorded in `negative_control.txt`).
