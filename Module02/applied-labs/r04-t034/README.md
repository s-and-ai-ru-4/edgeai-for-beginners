# R04-T034: Model-Manifest Selection (Offline Service Adapter)

This applied lab extends [Section 2: Qwen Family Fundamentals](../../02.QwenFamily.md) with a deterministic, offline model-manifest selection example.

## Scope & Simulation Notice

- **Invented teaching fixtures:** Fixture `A` (`min_ram_gb=4`, `max_context=2048`) and Fixture `B` (`min_ram_gb=8`, `max_context=4096`) are synthetic teaching values, not claims about real Qwen models, hardware, or cloud APIs.
- **Offline service adapter:** `select_eligible_models` accepts a `ManifestProvider` callable and defaults to `local_synthetic_manifest_adapter()`.
- **What this mock does NOT establish:** It does not establish live network/registry availability, authentication, dynamic quantization overhead, KV-cache memory growth at runtime, or real model inference quality/latency.

## Prerequisites

- Python 3 standard library (`python3`, no external packages, no model download, no GPU).

## Invocation

```bash
python3 Module02/applied-labs/r04-t034/example.py
```

## Expected Output

With budget `ram_budget_gb=6` and `requested_context=1024`, only fixture `A` is eligible and `B` is excluded with a RAM reason:

```json
{
  "ram_budget_gb": 6,
  "requested_context": 1024,
  "eligible": [
    {
      "id": "A",
      "name": "synthetic-qwen-fixture-a",
      "min_ram_gb": 4,
      "max_context": 2048
    }
  ],
  "excluded": [
    {
      "id": "B",
      "name": "synthetic-qwen-fixture-b",
      "reasons": [
        "requires RAM 8 GB, exceeds budget 6 GB"
      ]
    }
  ],
  "simulation_mode": true
}
```

## Automated Checks

```bash
python3 -m unittest discover -s Module02/applied-labs/r04-t034 -p "test_*.py"
```
