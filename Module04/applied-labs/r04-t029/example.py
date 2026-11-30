"""Validate a local GGUF manifest before calling a mock backend."""

import argparse
import json
from collections.abc import Mapping
from pathlib import Path


DEFAULT_MANIFEST = Path(__file__).with_name("fixtures") / "manifest.json"


def load_manifest(path):
    """Load a local JSON manifest and report file or syntax errors clearly."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise ValueError(f"cannot read manifest: {error}") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid manifest JSON: {error.msg}") from error


def validate_manifest(manifest, requested_context, manifest_dir):
    """Validate metadata and local file existence without loading a model."""
    if not isinstance(manifest, Mapping):
        raise ValueError("manifest must be a JSON object")
    if manifest.get("format") != "GGUF":
        raise ValueError("manifest format must be 'GGUF'")

    model_path = manifest.get("model_path")
    if not isinstance(model_path, str) or not model_path:
        raise ValueError("manifest model_path must be a non-empty string")
    model_file = Path(model_path)
    if not model_file.is_absolute():
        model_file = Path(manifest_dir) / model_file
    model_file = model_file.resolve()
    if not model_file.is_file():
        raise ValueError(f"local model file does not exist: {model_file}")

    max_context = manifest.get("max_context")
    if (
        isinstance(max_context, bool)
        or not isinstance(max_context, int)
        or max_context <= 0
    ):
        raise ValueError("manifest max_context must be a positive integer")
    if (
        isinstance(requested_context, bool)
        or not isinstance(requested_context, int)
        or requested_context <= 0
    ):
        raise ValueError("requested context must be a positive integer")
    if requested_context > max_context:
        raise ValueError(
            f"requested context {requested_context} exceeds "
            f"manifest max_context {max_context}"
        )

    return {
        "format": "GGUF",
        "model_file": model_file.name,
        "requested_context": requested_context,
        "max_context": max_context,
    }


def run_request(manifest_path, requested_context, backend):
    """Call the supplied backend only after local metadata validation passes."""
    manifest_path = Path(manifest_path).resolve()
    manifest = load_manifest(manifest_path)
    validated = validate_manifest(
        manifest, requested_context, manifest_path.parent
    )
    return backend(validated)


def mock_backend(validated):
    """Represent a successful hand-off without running llama.cpp or inference."""
    return {
        "mode": "mock validation; no llama.cpp process or model inference",
        "status": "accepted",
        **validated,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST,
        help="Local JSON manifest (default: bundled fixture)",
    )
    parser.add_argument(
        "--context",
        type=int,
        default=1024,
        help="Requested context size in tokens (default: 1024)",
    )
    args = parser.parse_args()

    try:
        result = run_request(args.manifest, args.context, mock_backend)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
