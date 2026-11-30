"""Phi model manifest selection with scenario assessment and applied questions."""

import argparse
import json
import os
import sys
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_PHI_SYNTHETIC_MANIFEST: List[Dict[str, Any]] = [
    {
        "name": "Fixture-A",
        "family": "Phi-Synthetic-Small",
        "description": "Synthetic small Phi-style teaching fixture",
        "required_ram_gb": 4,
        "max_context_window": 2048,
    },
    {
        "name": "Fixture-B",
        "family": "Phi-Synthetic-Medium",
        "description": "Synthetic medium Phi-style teaching fixture",
        "required_ram_gb": 8,
        "max_context_window": 4096,
    },
]

APPLIED_QUESTIONS: List[Dict[str, str]] = [
    {
        "question_id": "Q1_predict_output",
        "topic": "Predict an output",
        "question": (
            "Given Fixture A (RAM 4 GB, context 2048) and Fixture B (RAM 8 GB, context 4096) "
            "with a RAM budget of 6.0 GB and requested context of 1024 tokens, which models are admitted?"
        ),
        "answer": "Only Fixture-A is admitted (admitted_models: ['Fixture-A']). Fixture-B is excluded.",
        "rationale": (
            "Fixture-A satisfies both constraints (RAM: 4 <= 6.0 GB; context: 2048 >= 1024). "
            "Fixture-B requires 8 GB RAM which exceeds the 6.0 GB budget, despite satisfying the context requirement."
        ),
        "executable_check": "test_question_1_predict_output",
    },
    {
        "question_id": "Q2_diagnose_failure",
        "topic": "Diagnose a failure",
        "question": (
            "Why does requesting a context of 4096 tokens under a 6.0 GB RAM budget fail to admit either model?"
        ),
        "answer": (
            "Both models are excluded: Fixture-A fails on context window (2048 < 4096), "
            "while Fixture-B fails on RAM budget (8 > 6.0)."
        ),
        "rationale": (
            "The filter independently checks both constraints. Fixture-A's context capacity is exceeded, "
            "and Fixture-B's memory footprint exceeds available system memory."
        ),
        "executable_check": "test_question_2_diagnose_failure",
    },
    {
        "question_id": "Q3_choose_boundary_policy",
        "topic": "Choose a boundary policy",
        "question": (
            "If a model's required RAM exactly equals the budget (e.g. 4.0 GB required with a 4.0 GB budget), "
            "does the policy admit or reject it?"
        ),
        "answer": "The policy admits the model under inclusive boundary equality (required_ram <= ram_budget).",
        "rationale": (
            "Inclusive equality allows fully provisioned allocations without artificial buffer waste. "
            "At 4.0 GB RAM budget and 1024 context, Fixture-A is admitted cleanly."
        ),
        "executable_check": "test_question_3_choose_boundary_policy",
    },
]


def select_phi_models(
    manifest: List[Dict[str, Any]],
    ram_budget_gb: float,
    requested_context: int,
) -> Dict[str, Any]:
    """Filter synthetic Phi model manifest by RAM budget and requested context window."""
    if ram_budget_gb <= 0:
        raise ValueError("ram_budget_gb must be positive")
    if requested_context <= 0:
        raise ValueError("requested_context must be positive")

    admitted: List[Dict[str, Any]] = []
    excluded: List[Dict[str, Any]] = []

    for model in manifest:
        name = model.get("name", "unnamed_model")
        req_ram = model.get("required_ram_gb", 0)
        max_ctx = model.get("max_context_window", 0)

        reasons = []
        if req_ram > ram_budget_gb:
            reasons.append(f"Required RAM ({req_ram} GB) exceeds budget ({ram_budget_gb} GB)")
        if max_ctx < requested_context:
            reasons.append(
                f"Max context window ({max_ctx}) is smaller than requested context ({requested_context})"
            )

        if not reasons:
            admitted.append(model)
        else:
            excluded.append({
                "name": name,
                "reasons": reasons,
                "model": model,
            })

    return {
        "ram_budget_gb": ram_budget_gb,
        "requested_context": requested_context,
        "total_evaluated": len(manifest),
        "admitted_count": len(admitted),
        "excluded_count": len(excluded),
        "admitted_models": admitted,
        "excluded_models": excluded,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Phi model manifest selection with applied scenario assessment."
    )
    parser.add_argument(
        "--ram-budget",
        type=float,
        default=6.0,
        help="Local RAM budget in GB (default: 6.0)",
    )
    parser.add_argument(
        "--context",
        type=int,
        default=1024,
        help="Requested context window in tokens (default: 1024)",
    )
    parser.add_argument(
        "--manifest",
        help="JSON file path or string with candidate models",
    )
    parser.add_argument(
        "--questions",
        action="store_true",
        help="Display the three applied scenario assessment questions and checks",
    )

    args = parser.parse_args()

    if args.questions:
        print(json.dumps(APPLIED_QUESTIONS, indent=2))
        sys.exit(0)

    manifest = DEFAULT_PHI_SYNTHETIC_MANIFEST
    if args.manifest:
        if os.path.exists(args.manifest):
            with open(args.manifest, "r", encoding="utf-8") as f:
                manifest = json.load(f)
        else:
            manifest = json.loads(args.manifest)

    try:
        result = select_phi_models(
            manifest=manifest,
            ram_budget_gb=args.ram_budget,
            requested_context=args.context,
        )
    except ValueError as err:
        parser.error(str(err))

    print(json.dumps(result, indent=2))
    sys.exit(0)


if __name__ == "__main__":
    main()
