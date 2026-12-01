# R04-T038 Check Evidence

- **Task:** R04-T038 (bounded conversation memory — evaluation experiment)
- **Tool Versions:** Python 3.9.6 (`python3 -m unittest`), macOS

## Inputs & Expected vs. Actual Results

1. **Contract fixture (`A, B, C, D` with `max_records=3` and caller list mutation):** Expected `["B", "C", "D"]`. Actual: `["B", "C", "D"]`.
2. **Controlled 3-configuration comparison (`max_records` = `2, 3, 5` on 10 records):**
   - `2`: `retained_count=2`, `evicted_count=8`, `retention_ratio=0.2`, `copy_isolation_verified=true`
   - `3`: `retained_count=3`, `evicted_count=7`, `retention_ratio=0.3`, `copy_isolation_verified=true`
   - `5`: `retained_count=5`, `evicted_count=5`, `retention_ratio=0.5`, `copy_isolation_verified=true`
3. **Boundary & failure (`max_records=0` or empty record):** Raises `ValueError`.

## Automated Check Command

```bash
python3 -m unittest discover -s Module06/applied-labs/r04-t038 -p "test_*.py" -v
```

Output: `Ran 5 tests in 0.033s — OK` (exit code 0).
