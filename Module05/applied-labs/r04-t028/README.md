# Local parameter-count fixture (R04-T028)

This Python 3 standard-library example counts parameter elements in a local
named-parameter manifest and applies a prefix-based freeze rule. It is a
**simulation only**: it does not load a model, change `requires_grad`, run
training, download weights, or estimate device memory or performance.

## Fixture and normal result

The bundled local fixture contains:

```json
[
  {"name": "encoder.weight", "numel": 100},
  {"name": "head.weight", "numel": 20}
]
```

The default freeze prefix is `encoder.`. Run from the repository root with
Python 3; no third-party package, credential, GPU, or physical device is
required:

```sh
python3 Module05/applied-labs/r04-t028/example.py
```

Expected output:

```json
{
  "mode": "local manifest simulation; no model loaded or trained",
  "parameters": [
    {
      "name": "encoder.weight",
      "numel": 100,
      "trainable": false
    },
    {
      "name": "head.weight",
      "numel": 20,
      "trainable": true
    }
  ],
  "total_parameters": 120,
  "trainable_parameters": 20,
  "frozen_parameters": 100,
  "freeze_prefixes": [
    "encoder."
  ],
  "matched_freeze_prefixes": [
    "encoder."
  ],
  "unmatched_freeze_prefixes": []
}
```

An unrecognized freeze prefix is surfaced in `unmatched_freeze_prefixes`
rather than silently treated as a successful match:

```sh
python3 Module05/applied-labs/r04-t028/example.py \
  --freeze-prefix encoder. \
  --freeze-prefix decoder.
```

The `decoder.` prefix is listed as unmatched; counts remain 120 total and 20
trainable.

## Missing-data failure and recovery

Each manifest entry requires both a non-empty `name` and a non-negative integer
`numel`. This input omits `numel`, so validation exits non-zero and explains
which required field is missing:

```sh
python3 Module05/applied-labs/r04-t028/example.py \
  --manifest-json '[{"name":"encoder.weight"}]' \
  --freeze-prefix encoder.
```

Expected error:

```text
example.py: error: manifest entry 1 is missing required field 'numel'
```

The next fresh invocation supplies the valid local fixture as JSON and recovers
with the expected counts:

```sh
python3 Module05/applied-labs/r04-t028/example.py \
  --manifest-json '[{"name":"encoder.weight","numel":100},{"name":"head.weight","numel":20}]' \
  --freeze-prefix encoder.
```

Expected counts: `total_parameters=120`, `trainable_parameters=20`, and
`frozen_parameters=100`.

## Boundary and automated checks

Prefix matching uses `str.startswith`; a prefix equal to the full parameter
name also matches that parameter:

```sh
python3 Module05/applied-labs/r04-t028/example.py \
  --freeze-prefix encoder.weight
```

It reports `encoder.weight` as matched and retains the same totals. Run the
standard-library test suite from the repository root:

```sh
python3 -m unittest discover \
  -s Module05/applied-labs/r04-t028 \
  -p "test_*.py"
```

The tests cover the normal fixture, unmatched and boundary prefixes, missing
data, recovery in a fresh process, and rejection of a deliberately corrupted
result. They do not measure actual model size, training behavior, hardware
requirements, or trained-model quality.
