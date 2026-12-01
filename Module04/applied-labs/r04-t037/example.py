"""Optimization-stage ordering and artifact provenance validator for R04-T037.

This is a local pipeline-validation fixture using synthetic artifact IDs; it
does not export, quantize, or benchmark real models on hardware.
"""

from __future__ import annotations

import json
from typing import Any


REQUIRED_STAGE_ORDER = ("export", "quantize", "benchmark")


def validate_optimization_plan(
    stages: list[dict[str, str]],
    initial_artifacts: list[str] | None = None,
) -> dict[str, Any]:
    """Validate stage ordering (export -> quantize -> benchmark) and artifact IDs."""
    if not stages:
        return {
            "accepted": False,
            "error_code": "EMPTY_PLAN",
            "reason": "Optimization plan must contain at least one stage.",
            "simulation_mode": True,
        }

    known_artifacts = set(initial_artifacts or [])
    seen_stages: list[str] = []
    stage_index_map: dict[str, int] = {}
    provenance: list[dict[str, str]] = []

    for idx, stage_spec in enumerate(stages):
        stage_name = stage_spec.get("stage", "")
        input_id = stage_spec.get("input_artifact", "")
        output_id = stage_spec.get("output_artifact", "")

        if stage_name not in REQUIRED_STAGE_ORDER:
            return {
                "accepted": False,
                "error_code": "UNKNOWN_STAGE",
                "reason": f"Stage '{stage_name}' is not in {list(REQUIRED_STAGE_ORDER)}.",
                "simulation_mode": True,
            }

        if stage_name in stage_index_map:
            return {
                "accepted": False,
                "error_code": "DUPLICATE_STAGE",
                "reason": f"Stage '{stage_name}' appears more than once.",
                "simulation_mode": True,
            }

        if not input_id or input_id not in known_artifacts:
            return {
                "accepted": False,
                "error_code": "UNKNOWN_ARTIFACT",
                "reason": (
                    f"Stage '{stage_name}' references unknown input_artifact '{input_id}'."
                ),
                "simulation_mode": True,
            }

        if not output_id or output_id in known_artifacts:
            return {
                "accepted": False,
                "error_code": "INVALID_OUTPUT_ARTIFACT",
                "reason": (
                    f"Stage '{stage_name}' must declare a new non-empty output_artifact."
                ),
                "simulation_mode": True,
            }

        stage_index_map[stage_name] = idx
        seen_stages.append(stage_name)
        known_artifacts.add(output_id)
        provenance.append(
            {
                "stage": stage_name,
                "input_artifact": input_id,
                "output_artifact": output_id,
            }
        )

    if seen_stages != list(REQUIRED_STAGE_ORDER):
        return {
            "accepted": False,
            "error_code": "INVALID_STAGE_ORDER",
            "reason": (
                f"Expected stage order {list(REQUIRED_STAGE_ORDER)}, got {seen_stages}."
            ),
            "simulation_mode": True,
        }

    return {
        "accepted": True,
        "stage_order": seen_stages,
        "provenance": provenance,
        "known_artifacts": sorted(known_artifacts),
        "simulation_mode": True,
    }


def worked_example_plan() -> tuple[list[dict[str, str]], list[str]]:
    """Return the exact worked example fixture."""
    initial = ["raw-model-v1"]
    stages = [
        {
            "stage": "export",
            "input_artifact": "raw-model-v1",
            "output_artifact": "onnx-fp32-v1",
        },
        {
            "stage": "quantize",
            "input_artifact": "onnx-fp32-v1",
            "output_artifact": "onnx-int8-v1",
        },
        {
            "stage": "benchmark",
            "input_artifact": "onnx-int8-v1",
            "output_artifact": "bench-report-v1",
        },
    ]
    return stages, initial


def main() -> None:
    """Run the worked example and print its validation result."""
    stages, initial = worked_example_plan()
    result = validate_optimization_plan(stages, initial_artifacts=initial)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
