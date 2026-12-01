# R04-T034 Check Evidence

- **Task:** R04-T034 (model-manifest selection — offline service adapter)
- **Tool Versions:** Python 3.9.6 (`python3 -m unittest`), macOS

## Inputs & Expected vs. Actual Results

1. **Default teaching fixture (`ram_budget_gb=6`, `requested_context=1024`):**
   - Expected: `eligible = ["A"]`, `excluded = ["B"]` (RAM 8 GB > budget 6 GB).
   - Actual: `eligible = ["A"]`, `excluded = ["B"]` with reason `"requires RAM 8 GB, exceeds budget 6 GB"`, `simulation_mode = true`.
2. **Boundary (`ram_budget_gb=8`, `requested_context=2048` and `4096`):**
   - Expected: At 2048 both A and B admitted; at 4096 only B admitted.
   - Actual: Matches expected.
3. **Failure / invalid input (`ram_budget_gb=0` or `requested_context=0`):**
   - Expected: Raises `ValueError` (non-zero exit on assertion failure).
   - Actual: Raises `ValueError`.

## Automated Check Command

```bash
python3 -m unittest discover -s Module02/applied-labs/r04-t034 -p "test_*.py" -v
```

Output: `Ran 6 tests in 0.034s — OK` (exit code 0).
