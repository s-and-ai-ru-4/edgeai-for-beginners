# Local GGUF manifest validation (R04-T029)

This Python 3 standard-library example checks a local manifest before passing
validated metadata to a mock backend. The checks cover the declared format,
model-file existence, a positive manifest context limit, and a positive
requested context no greater than that limit.

The fixture's `tiny-model.gguf` is a short text file, **not** GGUF data or model
weights. The format check trusts the manifest's `format` value; it does not
inspect file contents, load a model, call llama.cpp, or measure inference,
hardware, cloud-service, or trained-model behavior. The backend is explicitly
a mock that returns a canned validation result.

## Fixture and normal result

The local [manifest](./fixtures/manifest.json) declares `format: GGUF`,
`model_path: tiny-model.gguf`, and `max_context: 2048`. From the repository
root, run:

```sh
python3 Module04/applied-labs/r04-t029/example.py \
  --manifest Module04/applied-labs/r04-t029/fixtures/manifest.json \
  --context 1024
```

Expected output:

```json
{
  "mode": "mock validation; no llama.cpp process or model inference",
  "status": "accepted",
  "format": "GGUF",
  "model_file": "tiny-model.gguf",
  "requested_context": 1024,
  "max_context": 2048
}
```

Only Python 3 and a local checkout are required. No package installation,
credentials, model download, GPU, or physical device is needed.

## Three-request comparison

The metric is the **validation decision** for each requested context against
the same fixture. Each invocation is a fresh process:

| Requested context | Observed result | Correctness |
|---:|---|---|
| 1024 | accepted | Within the 2048 limit |
| 2048 | accepted | Exactly at the limit |
| 4096 | rejected, exit code 2 | Exceeds the declared limit |

Commands for the boundary and over-limit cases:

```sh
python3 Module04/applied-labs/r04-t029/example.py \
  --manifest Module04/applied-labs/r04-t029/fixtures/manifest.json \
  --context 2048

python3 Module04/applied-labs/r04-t029/example.py \
  --manifest Module04/applied-labs/r04-t029/fixtures/manifest.json \
  --context 4096
```

The trade-off shown is only that requests up to the declared ceiling pass this
contract check, while a larger request is blocked before backend hand-off. No
latency, memory use, output quality, or model accuracy is measured or implied.

## Missing local file and tests

The checked-in missing-path manifest points to a file that does not exist. This
command exits non-zero with a `local model file does not exist` error and
produces no backend result:

```sh
python3 Module04/applied-labs/r04-t029/example.py \
  --manifest Module04/applied-labs/r04-t029/fixtures/missing-model-manifest.json \
  --context 1024
```

The automated checks also inject a backend spy and confirm that a missing model
file and an unsupported format fail before the backend is called. Run the
standard-library test suite from the repository root:

```sh
python3 -m unittest discover \
  -s Module04/applied-labs/r04-t029 \
  -p "test_*.py"
```

These are local contract checks only; they do not prove compatibility with
llama.cpp or validate a genuine GGUF model.
