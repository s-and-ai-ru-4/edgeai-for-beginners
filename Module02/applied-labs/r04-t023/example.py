#!/usr/bin/env python3
"""
Module02 Applied Lab R04-T023: Model Manifest Selection - Comparing Two Approaches

Contract:
- Manifest contains synthetic model entries with RAM (min_ram_gb) and context (max_context_tokens) limits.
- Evaluates against an available RAM budget and requested context window.
- Reports eligible models and explicit reasons for excluded models.
- Fixture A (RAM: 4 GB, Context: 2048) and Fixture B (RAM: 8 GB, Context: 4096)
  with budget RAM: 6 GB and requested context: 1024 tokens admits only Fixture A.

Focus:
- Compare direct rule-based implementation with a simpler independent calculation / decision table.
- Both run against identical inputs to verify consistency and highlight architectural trade-offs.

Scope & Simplification notice:
- Values are invented teaching fixtures for educational illustration, not official benchmarks or claims
  about real Gemma model weights or physical hardware behavior.
"""

from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class ModelManifestEntry:
    """Represents a model entry in a local manifest."""
    model_id: str
    display_name: str
    min_ram_gb: float
    max_context_tokens: int
    family: str = "Synthetic-Gemma-Fixture"


# Canonical educational fixtures specified in task R04-T023
CANONICAL_FIXTURES: List[ModelManifestEntry] = [
    ModelManifestEntry(
        model_id="fixture-a",
        display_name="Fixture A (Teaching Mock)",
        min_ram_gb=4.0,
        max_context_tokens=2048,
    ),
    ModelManifestEntry(
        model_id="fixture-b",
        display_name="Fixture B (Teaching Mock)",
        min_ram_gb=8.0,
        max_context_tokens=4096,
    ),
]


def select_eligible_direct(
    manifest: List[ModelManifestEntry],
    ram_budget_gb: float,
    requested_context_tokens: int,
) -> Dict[str, Any]:
    """
    Approach 1: Direct Implementation.
    Sequentially inspects each model entry against budget constraints,
    collecting granular diagnostic messages explaining why non-eligible models fail.
    """
    eligible: List[ModelManifestEntry] = []
    excluded: Dict[str, List[str]] = {}

    for entry in manifest:
        reasons: List[str] = []
        if entry.min_ram_gb > ram_budget_gb:
            reasons.append(
                f"RAM requirement ({entry.min_ram_gb} GB) exceeds budget ({ram_budget_gb} GB)"
            )
        if entry.max_context_tokens < requested_context_tokens:
            reasons.append(
                f"Context capacity ({entry.max_context_tokens} tokens) is less than requested ({requested_context_tokens} tokens)"
            )

        if not reasons:
            eligible.append(entry)
        else:
            excluded[entry.model_id] = reasons

    return {
        "approach": "Direct Implementation",
        "eligible_ids": [m.model_id for m in eligible],
        "eligible_models": eligible,
        "excluded": excluded,
    }


def select_eligible_independent_table(
    manifest: List[ModelManifestEntry],
    ram_budget_gb: float,
    requested_context_tokens: int,
) -> Dict[str, Any]:
    """
    Approach 2: Simpler Independent Calculation / Decision Table.
    Uses an independent boolean matrix evaluation where constraints are calculated as
    orthogonal predicate vectors, serving as a clean reference oracle for verification.
    """
    decision_matrix: Dict[str, Dict[str, bool]] = {}
    for entry in manifest:
        ram_satisfied = entry.min_ram_gb <= ram_budget_gb
        context_satisfied = entry.max_context_tokens >= requested_context_tokens
        decision_matrix[entry.model_id] = {
            "ram_satisfied": ram_satisfied,
            "context_satisfied": context_satisfied,
            "eligible": ram_satisfied and context_satisfied,
        }

    eligible_ids = [m.model_id for m in manifest if decision_matrix[m.model_id]["eligible"]]
    excluded: Dict[str, List[str]] = {}
    for m in manifest:
        if not decision_matrix[m.model_id]["eligible"]:
            reasons = []
            if not decision_matrix[m.model_id]["ram_satisfied"]:
                reasons.append(f"RAM check failed: {m.min_ram_gb}GB > {ram_budget_gb}GB budget")
            if not decision_matrix[m.model_id]["context_satisfied"]:
                reasons.append(f"Context check failed: {m.max_context_tokens} < {requested_context_tokens} tokens requested")
            excluded[m.model_id] = reasons

    return {
        "approach": "Independent Decision Table",
        "eligible_ids": eligible_ids,
        "eligible_models": [m for m in manifest if m.model_id in eligible_ids],
        "excluded": excluded,
        "decision_matrix": decision_matrix,
    }


def compare_selection_approaches(
    manifest: List[ModelManifestEntry],
    ram_budget_gb: float,
    requested_context_tokens: int,
) -> Dict[str, Any]:
    """
    Executes both approaches on identical inputs, asserting consensus on
    eligible models and exclusion decisions while reporting comparison metrics.
    """
    direct_result = select_eligible_direct(manifest, ram_budget_gb, requested_context_tokens)
    table_result = select_eligible_independent_table(manifest, ram_budget_gb, requested_context_tokens)

    direct_ids = set(direct_result["eligible_ids"])
    table_ids = set(table_result["eligible_ids"])
    direct_excluded_ids = set(direct_result["excluded"].keys())
    table_excluded_ids = set(table_result["excluded"].keys())

    consensus = (direct_ids == table_ids) and (direct_excluded_ids == table_excluded_ids)

    return {
        "inputs": {
            "ram_budget_gb": ram_budget_gb,
            "requested_context_tokens": requested_context_tokens,
            "manifest_size": len(manifest),
        },
        "consensus": consensus,
        "eligible_ids": sorted(list(direct_ids)),
        "excluded_ids": sorted(list(direct_excluded_ids)),
        "direct_excluded_details": direct_result["excluded"],
        "table_decision_matrix": table_result["decision_matrix"],
    }


def run_demo() -> None:
    """Runs the canonical scenario specified in R04-T023."""
    ram_budget = 6.0
    requested_context = 1024

    print("======================================================================")
    print("R04-T023: Synthetic Model Manifest Selection Demo")
    print("Teaching Mock: Values are synthetic fixtures, not hardware benchmarks.")
    print("======================================================================")
    print(f"Inputs: RAM Budget = {ram_budget} GB | Requested Context = {requested_context} tokens\n")
    print("Manifest Entries:")
    for entry in CANONICAL_FIXTURES:
        print(f" - {entry.model_id}: min_ram={entry.min_ram_gb} GB, max_context={entry.max_context_tokens} tokens")
    print("\nRunning Comparison between Direct Implementation and Independent Decision Table...")

    comparison = compare_selection_approaches(CANONICAL_FIXTURES, ram_budget, requested_context)

    print(f"\nConsensus Reached: {comparison['consensus']}")
    print(f"Eligible Models: {comparison['eligible_ids']}")
    print(f"Excluded Models: {comparison['excluded_ids']}")
    print("\nExclusion Diagnostics (Direct Approach):")
    for mid, reasons in comparison["direct_excluded_details"].items():
        for r in reasons:
            print(f" - [{mid}] {r}")

    print("\nDecision Matrix (Independent Table Approach):")
    for mid, row in comparison["table_decision_matrix"].items():
        print(f" - [{mid}] ram_ok={row['ram_satisfied']}, context_ok={row['context_satisfied']} => eligible={row['eligible']}")


if __name__ == "__main__":
    run_demo()
