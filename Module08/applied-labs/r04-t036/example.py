"""Model-manifest selection with failure and recovery example for R04-T036.

Values in the default fixture are invented teaching fixtures, not claims about
real open-source models, hardware, or cloud services.
"""

from __future__ import annotations

import json
from typing import Any


DEFAULT_MANIFEST: list[dict[str, Any]] = [
    {
        "id": "A",
        "name": "synthetic-open-model-a",
        "min_ram_gb": 4,
        "max_context": 2048,
    },
    {
        "id": "B",
        "name": "synthetic-open-model-b",
        "min_ram_gb": 8,
        "max_context": 4096,
    },
]


class ManifestRequestError(ValueError):
    """Raised when a selection request has invalid or missing parameters."""


def _validate_entry(entry: dict[str, Any]) -> str | None:
    """Return an error explanation if a manifest entry has missing/invalid data."""
    required = ("id", "name", "min_ram_gb", "max_context")
    for field in required:
        if field not in entry or entry[field] is None:
            return f"missing required field '{field}'"

    min_ram = entry["min_ram_gb"]
    max_ctx = entry["max_context"]
    if isinstance(min_ram, bool) or not isinstance(min_ram, (int, float)) or min_ram <= 0:
        return f"invalid min_ram_gb={min_ram!r}; expected positive number"
    if isinstance(max_ctx, bool) or not isinstance(max_ctx, int) or max_ctx <= 0:
        return f"invalid max_context={max_ctx!r}; expected positive integer"
    return None


def select_eligible_models(
    ram_budget_gb: float,
    requested_context: int,
    manifest: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Select eligible models and explain excluded or invalid manifest entries."""
    if isinstance(ram_budget_gb, bool) or not isinstance(ram_budget_gb, (int, float)) or ram_budget_gb <= 0:
        raise ManifestRequestError(
            f"Invalid ram_budget_gb={ram_budget_gb!r}: must be a positive number."
        )
    if isinstance(requested_context, bool) or not isinstance(requested_context, int) or requested_context <= 0:
        raise ManifestRequestError(
            f"Invalid requested_context={requested_context!r}: must be a positive integer."
        )

    entries = DEFAULT_MANIFEST if manifest is None else manifest
    eligible: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    invalid_entries: list[dict[str, Any]] = []

    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            invalid_entries.append(
                {"index": index, "error": "manifest entry must be a dict"}
            )
            continue

        entry_error = _validate_entry(entry)
        if entry_error is not None:
            invalid_entries.append(
                {
                    "index": index,
                    "id": entry.get("id"),
                    "error": entry_error,
                }
            )
            continue

        reasons: list[str] = []
        if entry["min_ram_gb"] > ram_budget_gb:
            reasons.append(
                f"requires RAM {entry['min_ram_gb']} GB, exceeds budget {ram_budget_gb} GB"
            )
        if entry["max_context"] < requested_context:
            reasons.append(
                f"max context {entry['max_context']} is below requested {requested_context}"
            )

        if reasons:
            excluded.append(
                {"id": entry["id"], "name": entry["name"], "reasons": reasons}
            )
        else:
            eligible.append(dict(entry))

    return {
        "ram_budget_gb": ram_budget_gb,
        "requested_context": requested_context,
        "eligible": eligible,
        "excluded": excluded,
        "invalid_entries": invalid_entries,
        "simulation_mode": True,
    }


def evaluate_requests_with_recovery(
    requests: list[dict[str, Any]],
    manifest: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Process a sequence of requests, recording errors and recovering on valid inputs."""
    outcomes: list[dict[str, Any]] = []
    for req in requests:
        try:
            result = select_eligible_models(
                ram_budget_gb=req.get("ram_budget_gb"),
                requested_context=req.get("requested_context"),
                manifest=manifest,
            )
            outcomes.append({"status": "ok", "result": result})
        except ManifestRequestError as exc:
            outcomes.append(
                {
                    "status": "error",
                    "error": str(exc),
                    "recovered_on_next": True,
                }
            )
    return outcomes


def main() -> None:
    """Demonstrate an invalid/missing-data case followed by recovery on valid input."""
    manifest_with_missing_data = [
        {"id": "BROKEN", "name": "missing-ram-entry", "max_context": 2048},
        *DEFAULT_MANIFEST,
    ]
    sequence = [
        {"ram_budget_gb": -2, "requested_context": 1024},
        {"ram_budget_gb": 6, "requested_context": 1024},
    ]
    report = {
        "sequence_outcomes": evaluate_requests_with_recovery(
            sequence, manifest=manifest_with_missing_data
        ),
        "simulation_mode": True,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
