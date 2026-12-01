# R04-T036: Model-Manifest Selection (Failure and Recovery Example)

This applied lab extends [Session 3: Open-Source Model Discovery and Management](../../03.OpenSourceModels.md) with a local synthetic model-manifest selection example that demonstrates explicit failure reporting and recovery.

## Scope & Simulation Notice

- **Invented teaching fixtures:** Fixture `A` (`min_ram_gb=4`, `max_context=2048`) and Fixture `B` (`min_ram_gb=8`, `max_context=4096`) are synthetic teaching values, not claims about real models, hardware, or cloud services.
- **Failure & recovery focus:** Demonstrates both an invalid request (`ram_budget_gb=-2`) and a manifest entry with missing `min_ram_gb`, explains each error, and recovers cleanly on the next valid input (`ram_budget_gb=6`, `requested_context=1024` admitting only `A`).

## Prerequisites

- Python 3 standard library (`python3`, no external packages, no model download, no GPU).

## Invocation

```bash
python3 Module08/applied-labs/r04-t036/example.py
```

## Expected Output

- First request (`ram_budget_gb=-2`): `status: "error"` with explanation `"Invalid ram_budget_gb=-2: must be a positive number."`.
- Second request (`ram_budget_gb=6, requested_context=1024`): `status: "ok"`, `eligible: ["A"]`, `excluded: ["B"]`, and `invalid_entries` explaining `"missing required field 'min_ram_gb'"` for the broken manifest entry.

## Automated Checks

```bash
python3 -m unittest discover -s Module08/applied-labs/r04-t036 -p "test_*.py"
```
