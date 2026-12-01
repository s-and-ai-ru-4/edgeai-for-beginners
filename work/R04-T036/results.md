# R04-T036 Check Evidence

- **Task:** R04-T036 (model-manifest selection — failure and recovery example)
- **Tool Versions:** Python 3.9.6 (`python3 -m unittest`), macOS

## Inputs & Expected vs. Actual Results

1. **Default fixture (`ram_budget_gb=6, requested_context=1024`):** Expected `eligible=["A"]`, `excluded=["B"]` (RAM 8 GB > 6 GB). Actual: Matches expected.
2. **Invalid manifest entry (missing `min_ram_gb`):** Expected `invalid_entries` explains missing field while valid entries still evaluate. Actual: Matches expected.
3. **Invalid request (`ram_budget_gb=-2`) followed by valid request (`ram_budget_gb=6, requested_context=1024`):** Expected first returns `status="error"` with explanation and second recovers with `status="ok"` admitting `A`. Actual: Matches expected.

## Automated Check Command

```bash
python3 -m unittest discover -s Module08/applied-labs/r04-t036 -p "test_*.py" -v
```

Output: `Ran 5 tests in 0.032s — OK` (exit code 0).
