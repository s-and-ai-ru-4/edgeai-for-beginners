"""Select synthetic local model fixtures by RAM and context requirements."""

import argparse
import json


MODEL_MANIFEST = (
    {"id": "fixture-a", "ram_gb": 4, "context_tokens": 2048},
    {"id": "fixture-b", "ram_gb": 8, "context_tokens": 4096},
)


def evaluate_manifest(
    manifest=None, ram_budget_gb=6, requested_context_tokens=1024
):
    """Return eligibility results and a state snapshot after each processing step."""
    if ram_budget_gb < 0:
        raise ValueError("RAM budget cannot be negative")
    if requested_context_tokens <= 0:
        raise ValueError("Requested context must be greater than zero")

    models = tuple(MODEL_MANIFEST if manifest is None else manifest)
    evaluations = []
    for model in models:
        ram_fits = model["ram_gb"] <= ram_budget_gb
        context_fits = model["context_tokens"] >= requested_context_tokens
        reasons = []
        if not ram_fits:
            reasons.append(
                f"requires {model['ram_gb']} GB RAM; budget is {ram_budget_gb} GB"
            )
        if not context_fits:
            reasons.append(
                "supports "
                f"{model['context_tokens']} context tokens; "
                f"{requested_context_tokens} requested"
            )
        evaluations.append(
            {
                "id": model["id"],
                "ram_required_gb": model["ram_gb"],
                "context_capacity_tokens": model["context_tokens"],
                "ram_fits": ram_fits,
                "context_fits": context_fits,
                "eligible": ram_fits and context_fits,
                "exclusion_reasons": reasons,
            }
        )

    eligible_model_ids = [
        item["id"] for item in evaluations if item["eligible"]
    ]
    excluded_models = [
        {"id": item["id"], "reasons": item["exclusion_reasons"]}
        for item in evaluations
        if not item["eligible"]
    ]
    final_state = {
        "eligible_model_ids": eligible_model_ids,
        "excluded_models": excluded_models,
    }

    return {
        "mode": "synthetic local simulation; no model inference",
        "steps": [
            {
                "step": "manifest_loaded",
                "model_ids": [model["id"] for model in models],
            },
            {
                "step": "requirements_set",
                "ram_budget_gb": ram_budget_gb,
                "requested_context_tokens": requested_context_tokens,
            },
            {"step": "eligibility_evaluated", "evaluations": evaluations},
            {"step": "result_assembled", **final_state},
        ],
        **final_state,
    }


def assert_result_matches_trace(result):
    """Raise AssertionError if the final result does not follow the evaluation state."""
    evaluation_step = next(
        step for step in result["steps"] if step["step"] == "eligibility_evaluated"
    )
    final_step = next(
        step for step in result["steps"] if step["step"] == "result_assembled"
    )
    evaluations = evaluation_step["evaluations"]
    expected_eligible = [
        item["id"] for item in evaluations if item["eligible"]
    ]
    expected_excluded = [
        {"id": item["id"], "reasons": item["exclusion_reasons"]}
        for item in evaluations
        if not item["eligible"]
    ]
    expected = {
        "eligible_model_ids": expected_eligible,
        "excluded_models": expected_excluded,
    }
    if any(
        result[key] != value or final_step[key] != value
        for key, value in expected.items()
    ):
        raise AssertionError("Final output does not match the evaluated intermediate state")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ram-budget-gb", type=int, default=6)
    parser.add_argument("--requested-context-tokens", type=int, default=1024)
    args = parser.parse_args()

    try:
        result = evaluate_manifest(
            ram_budget_gb=args.ram_budget_gb,
            requested_context_tokens=args.requested_context_tokens,
        )
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
