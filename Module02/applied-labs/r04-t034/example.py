"""Deterministic offline model-manifest selection adapter for R04-T034.

Values in the default fixture are invented teaching fixtures, not claims about
real Qwen models, hardware, or cloud services.
"""

from __future__ import annotations

import json
from typing import Any, Callable, Protocol


class ManifestProvider(Protocol):
    """Callable interface abstracting an external model-manifest source."""

    def __call__(self) -> list[dict[str, Any]]:
        """Return a list of model manifest entries."""


def local_synthetic_manifest_adapter() -> list[dict[str, Any]]:
    """Deterministic local adapter supplying invented teaching fixtures."""
    return [
        {
            "id": "A",
            "name": "synthetic-qwen-fixture-a",
            "min_ram_gb": 4,
            "max_context": 2048,
        },
        {
            "id": "B",
            "name": "synthetic-qwen-fixture-b",
            "min_ram_gb": 8,
            "max_context": 4096,
        },
    ]


def select_eligible_models(
    ram_budget_gb: float,
    requested_context: int,
    manifest_provider: Callable[[], list[dict[str, Any]]] = local_synthetic_manifest_adapter,
) -> dict[str, Any]:
    """Select eligible models for a RAM budget and requested context length.

    Args:
        ram_budget_gb: Available RAM budget in gigabytes (must be > 0).
        requested_context: Required context length in tokens (must be > 0).
        manifest_provider: Callable returning manifest entries.

    Returns:
        Dictionary containing `eligible` entries, `excluded` entries with
        failure reasons, input parameters, and `simulation_mode` flag.
    """
    if ram_budget_gb <= 0:
        raise ValueError("ram_budget_gb must be positive")
    if requested_context <= 0:
        raise ValueError("requested_context must be positive")

    entries = manifest_provider()
    eligible: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []

    for entry in entries:
        reasons: list[str] = []
        min_ram = entry["min_ram_gb"]
        max_ctx = entry["max_context"]

        if min_ram > ram_budget_gb:
            reasons.append(
                f"requires RAM {min_ram} GB, exceeds budget {ram_budget_gb} GB"
            )
        if max_ctx < requested_context:
            reasons.append(
                f"max context {max_ctx} is below requested {requested_context}"
            )

        if reasons:
            excluded.append(
                {
                    "id": entry["id"],
                    "name": entry["name"],
                    "reasons": reasons,
                }
            )
        else:
            eligible.append(dict(entry))

    return {
        "ram_budget_gb": ram_budget_gb,
        "requested_context": requested_context,
        "eligible": eligible,
        "excluded": excluded,
        "simulation_mode": True,
    }


def main() -> None:
    """Run the documented teaching fixture (RAM 6 GB, context 1024)."""
    result = select_eligible_models(ram_budget_gb=6, requested_context=1024)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
