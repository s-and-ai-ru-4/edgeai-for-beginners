"""Model manifest selection with worked input-to-output explanation and regression checks."""

import argparse
import json
import os
import sys
from typing import Any, Dict, List, Optional

DEFAULT_SYNTHETIC_MANIFEST: List[Dict[str, Any]] = [
    {
        "name": "Fixture-A",
        "description": "Synthetic small Gemma-style teaching fixture",
        "required_ram_gb": 4,
        "max_context_window": 2048,
    },
    {
        "name": "Fixture-B",
        "description": "Synthetic medium Gemma-style teaching fixture",
        "required_ram_gb": 8,
        "max_context_window": 4096,
    },
]


def select_models(
    manifest: List[Dict[str, Any]],
    ram_budget_gb: float,
    requested_context: int,
) -> Dict[str, Any]:
    """Filter synthetic models by RAM and context requirements, reporting explicit exclusion reasons."""
    if ram_budget_gb <= 0:
        raise ValueError("ram_budget_gb must be positive")
    if requested_context <= 0:
        raise ValueError("requested_context must be positive")

    admitted: List[Dict[str, Any]] = []
    excluded: List[Dict[str, Any]] = []
    evaluations: List[Dict[str, Any]] = []

    for model in manifest:
        name = model.get("name", "unnamed_model")
        req_ram = model.get("required_ram_gb", 0)
        max_ctx = model.get("max_context_window", 0)

        reasons = []
        if req_ram > ram_budget_gb:
            reasons.append(
                f"Required RAM ({req_ram} GB) exceeds budget ({ram_budget_gb} GB)"
            )
        if max_ctx < requested_context:
            reasons.append(
                f"Max context window ({max_ctx}) is smaller than requested context ({requested_context})"
            )

        status = "admitted" if not reasons else "excluded"
        eval_record = {
            "name": name,
            "status": status,
            "required_ram_gb": req_ram,
            "max_context_window": max_ctx,
            "exclusion_reasons": reasons,
        }
        evaluations.append(eval_record)

        if not reasons:
            admitted.append(model)
        else:
            excluded.append({
                "name": name,
                "reasons": reasons,
                "model": model,
            })

    # Build worked explanation
    explanation_lines = [
        f"Input constraints: RAM budget = {ram_budget_gb} GB, requested context = {requested_context}.",
        f"Evaluating {len(manifest)} synthetic model candidate(s):",
    ]
    for ev in evaluations:
        if ev["status"] == "admitted":
            explanation_lines.append(
                f"- {ev['name']}: Admitted (RAM {ev['required_ram_gb']}GB <= {ram_budget_gb}GB, context {ev['max_context_window']} >= {requested_context})."
            )
        else:
            explanation_lines.append(
                f"- {ev['name']}: Excluded. Reason: {'; '.join(ev['exclusion_reasons'])}."
            )
    explanation_lines.append(
        f"Outcome: {len(admitted)} admitted ({[m['name'] for m in admitted]}), {len(excluded)} excluded."
    )

    return {
        "ram_budget_gb": ram_budget_gb,
        "requested_context": requested_context,
        "total_evaluated": len(manifest),
        "admitted_count": len(admitted),
        "excluded_count": len(excluded),
        "admitted_models": admitted,
        "excluded_models": excluded,
        "evaluations": evaluations,
        "worked_explanation": "\n".join(explanation_lines),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Filter synthetic model manifests based on local RAM budget and requested context window."
    )
    parser.add_argument(
        "--ram-budget",
        type=float,
        default=6.0,
        help="Available local RAM budget in GB (default: 6.0)",
    )
    parser.add_argument(
        "--context",
        type=int,
        default=1024,
        help="Requested inference context window (default: 1024)",
    )
    parser.add_argument(
        "--manifest",
        help="Path to JSON file with model manifest, or raw JSON string",
    )
    parser.add_argument(
        "--explain",
        action="store_true",
        help="Print worked step-by-step textual explanation",
    )

    args = parser.parse_args()

    manifest = DEFAULT_SYNTHETIC_MANIFEST
    if args.manifest:
        if os.path.exists(args.manifest):
            with open(args.manifest, "r", encoding="utf-8") as f:
                manifest = json.load(f)
        else:
            manifest = json.loads(args.manifest)

    try:
        result = select_models(
            manifest=manifest,
            ram_budget_gb=args.ram_budget,
            requested_context=args.context,
        )
    except ValueError as err:
        parser.error(str(err))

    if args.explain:
        print(result["worked_explanation"])
        print("-" * 50)

    print(json.dumps(result, indent=2))
    sys.exit(0)


if __name__ == "__main__":
    main()
