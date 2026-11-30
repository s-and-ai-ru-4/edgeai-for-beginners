# Local model eligibility fixture (R04-T033)

This standard-library-only example makes a **synthetic local simulation** of a
model-manifest eligibility check. It performs no model inference, download,
hardware detection, or cloud request. The fixture names and values are invented
for this exercise and are not measurements or metadata for Microsoft Mu or any
other real model.

## Fixture and selection rule

| Fixture ID | Required RAM | Context capacity |
| --- | ---: | ---: |
| `fixture-a` | 4 GB | 2048 tokens |
| `fixture-b` | 8 GB | 4096 tokens |

A fixture is eligible when its required RAM is no greater than the RAM budget
and its context capacity is no less than the requested context. Excluded
fixtures include each failed condition as a reason. The check is intentionally
limited to these two metadata fields; it does not estimate runtime overhead,
latency, power use, model quality, or device compatibility.

## Normal invocation and expected result

Prerequisite: Python 3. Run from the repository root:

```sh
python3 Module02/applied-labs/r04-t033/example.py \
  --ram-budget-gb 6 \
  --requested-context-tokens 1024
```

Expected output:

```json
{
  "mode": "synthetic local simulation; no model inference",
  "steps": [
    {
      "step": "manifest_loaded",
      "model_ids": [
        "fixture-a",
        "fixture-b"
      ]
    },
    {
      "step": "requirements_set",
      "ram_budget_gb": 6,
      "requested_context_tokens": 1024
    },
    {
      "step": "eligibility_evaluated",
      "evaluations": [
        {
          "id": "fixture-a",
          "ram_required_gb": 4,
          "context_capacity_tokens": 2048,
          "ram_fits": true,
          "context_fits": true,
          "eligible": true,
          "exclusion_reasons": []
        },
        {
          "id": "fixture-b",
          "ram_required_gb": 8,
          "context_capacity_tokens": 4096,
          "ram_fits": false,
          "context_fits": true,
          "eligible": false,
          "exclusion_reasons": [
            "requires 8 GB RAM; budget is 6 GB"
          ]
        }
      ]
    },
    {
      "step": "result_assembled",
      "eligible_model_ids": [
        "fixture-a"
      ],
      "excluded_models": [
        {
          "id": "fixture-b",
          "reasons": [
            "requires 8 GB RAM; budget is 6 GB"
          ]
        }
      ]
    }
  ],
  "eligible_model_ids": [
    "fixture-a"
  ],
  "excluded_models": [
    {
      "id": "fixture-b",
      "reasons": [
        "requires 8 GB RAM; budget is 6 GB"
      ]
    }
  ]
}
```

The snapshots record the loaded manifest, requested limits, per-fixture checks,
and assembled result. The tests verify that eligible and excluded outputs
follow the evaluated intermediate state, including a deliberate wrong-result
control.

## Boundary and failure checks

The exact RAM and context boundary is inclusive:

```sh
python3 Module02/applied-labs/r04-t033/example.py \
  --ram-budget-gb 8 \
  --requested-context-tokens 4096
```

At those exact limits, `fixture-b` is eligible and `fixture-a` is excluded
because its 2048-token context capacity is too small. An invalid negative RAM
budget exits nonzero and reports `RAM budget cannot be negative`:

```sh
python3 Module02/applied-labs/r04-t033/example.py \
  --ram-budget-gb -1 \
  --requested-context-tokens 1024
```

Run the automated checks from the repository root:

```sh
python3 -m unittest discover \
  -s Module02/applied-labs/r04-t033 \
  -p "test_*.py"
```
