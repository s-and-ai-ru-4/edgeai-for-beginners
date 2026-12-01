# R04-T038: Bounded Conversation Memory (Evaluation Experiment)

This applied lab extends [Section 03 - Model Context Protocol (MCP) Integration](../../03.IntroduceMCP.md) with a bounded arrival-order memory container and a controlled 3-configuration comparison.

## Scope & Simulation Notice

- **Contract:** `BoundedConversationMemory(max_records=3)` retains at most 3 records in arrival order (`A, B, C, D` → `["B", "C", "D"]`) and returns defensive copies so caller mutations do not alter stored memory.
- **Controlled experiment:** Compares capacities `2`, `3`, and `5` on a 10-record synthetic sequence using `retained_count`, `evicted_count`, `retention_ratio`, and `copy_isolation_verified`.
- **Limitation:** Measures deterministic retention/eviction trade-offs only (`simulation_mode: true`); it makes no claim about real-world model accuracy or live MCP servers.

## Prerequisites

- Python 3 standard library (`python3`).

## Invocation

```bash
python3 Module06/applied-labs/r04-t038/example.py
```

## Expected Output

- `contract_fixture.retained_after_caller_mutation`: `["B", "C", "D"]`
- `experiment_comparison`: 3 entries for `max_records` = `2, 3, 5` with `evicted_count` = `8, 7, 5` and `copy_isolation_verified: true`.

## Automated Checks

```bash
python3 -m unittest discover -s Module06/applied-labs/r04-t038 -p "test_*.py"
```
