"""Count trainable parameters in a local named-parameter manifest."""

import argparse
import json
from collections.abc import Mapping, Sequence


DEFAULT_MANIFEST = (
    {"name": "encoder.weight", "numel": 100},
    {"name": "head.weight", "numel": 20},
)
DEFAULT_FREEZE_PREFIXES = ("encoder.",)


def count_parameters(manifest, freeze_prefixes):
    """Count total and trainable elements in a validated local manifest."""
    if not isinstance(manifest, Sequence) or isinstance(manifest, (str, bytes)):
        raise ValueError("manifest must be a non-empty list of named parameters")
    if not manifest:
        raise ValueError("manifest must be a non-empty list of named parameters")
    if not isinstance(freeze_prefixes, Sequence) or isinstance(
        freeze_prefixes, (str, bytes)
    ):
        raise ValueError("freeze prefixes must be a list of non-empty strings")
    if any(not isinstance(prefix, str) or not prefix for prefix in freeze_prefixes):
        raise ValueError("freeze prefixes must be a list of non-empty strings")

    names = set()
    parameters = []
    for index, entry in enumerate(manifest, start=1):
        if not isinstance(entry, Mapping):
            raise ValueError(f"manifest entry {index} must be an object")
        if "name" not in entry:
            raise ValueError(f"manifest entry {index} is missing required field 'name'")
        if "numel" not in entry:
            raise ValueError(
                f"manifest entry {index} is missing required field 'numel'"
            )

        name = entry["name"]
        numel = entry["numel"]
        if not isinstance(name, str) or not name:
            raise ValueError(f"manifest entry {index} has an invalid 'name'")
        if name in names:
            raise ValueError(f"manifest contains duplicate parameter name {name!r}")
        if isinstance(numel, bool) or not isinstance(numel, int) or numel < 0:
            raise ValueError(
                f"manifest entry {index} has invalid 'numel': "
                "expected a non-negative integer"
            )

        names.add(name)
        is_trainable = not any(name.startswith(prefix) for prefix in freeze_prefixes)
        parameters.append(
            {"name": name, "numel": numel, "trainable": is_trainable}
        )

    matched_prefixes = [
        prefix
        for prefix in freeze_prefixes
        if any(parameter["name"].startswith(prefix) for parameter in parameters)
    ]
    unmatched_prefixes = [
        prefix for prefix in freeze_prefixes if prefix not in matched_prefixes
    ]
    total = sum(parameter["numel"] for parameter in parameters)
    trainable = sum(
        parameter["numel"] for parameter in parameters if parameter["trainable"]
    )

    return {
        "mode": "local manifest simulation; no model loaded or trained",
        "parameters": parameters,
        "total_parameters": total,
        "trainable_parameters": trainable,
        "frozen_parameters": total - trainable,
        "freeze_prefixes": list(freeze_prefixes),
        "matched_freeze_prefixes": matched_prefixes,
        "unmatched_freeze_prefixes": unmatched_prefixes,
    }


def assert_result_consistent(result):
    """Raise AssertionError if the summary disagrees with its parameter rows."""
    parameters = result.get("parameters")
    prefixes = result.get("freeze_prefixes")
    if not isinstance(parameters, list) or not isinstance(prefixes, list):
        raise AssertionError("Result is missing parameter rows or freeze prefixes")
    if any(not isinstance(prefix, str) for prefix in prefixes):
        raise AssertionError("Result contains an invalid freeze prefix")

    total = 0
    trainable = 0
    matched = set()
    for parameter in parameters:
        if not isinstance(parameter, dict):
            raise AssertionError("Result contains an invalid parameter row")
        name = parameter.get("name")
        numel = parameter.get("numel")
        is_trainable = parameter.get("trainable")
        if (
            not isinstance(name, str)
            or isinstance(numel, bool)
            or not isinstance(numel, int)
            or not isinstance(is_trainable, bool)
        ):
            raise AssertionError("Result contains an invalid parameter row")

        matching = [prefix for prefix in prefixes if name.startswith(prefix)]
        expected_trainable = not matching
        if is_trainable != expected_trainable:
            raise AssertionError(f"Trainable flag is incorrect for {name!r}")
        matched.update(matching)
        total += numel
        if is_trainable:
            trainable += numel

    expected_matched = [prefix for prefix in prefixes if prefix in matched]
    expected_unmatched = [
        prefix for prefix in prefixes if prefix not in expected_matched
    ]
    if (
        result.get("total_parameters") != total
        or result.get("trainable_parameters") != trainable
        or result.get("frozen_parameters") != total - trainable
        or result.get("matched_freeze_prefixes") != expected_matched
        or result.get("unmatched_freeze_prefixes") != expected_unmatched
    ):
        raise AssertionError("Parameter totals or prefix reports are inconsistent")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manifest-json",
        help="Local JSON array of named parameters; defaults to the bundled fixture",
    )
    parser.add_argument(
        "--freeze-prefix",
        action="append",
        dest="freeze_prefixes",
        help="Prefix to freeze; may be supplied more than once",
    )
    args = parser.parse_args()

    manifest = DEFAULT_MANIFEST
    if args.manifest_json is not None:
        try:
            manifest = json.loads(args.manifest_json)
        except json.JSONDecodeError as error:
            parser.error(f"manifest JSON is invalid: {error.msg}")
    freeze_prefixes = (
        args.freeze_prefixes
        if args.freeze_prefixes is not None
        else DEFAULT_FREEZE_PREFIXES
    )

    try:
        result = count_parameters(manifest, freeze_prefixes)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
