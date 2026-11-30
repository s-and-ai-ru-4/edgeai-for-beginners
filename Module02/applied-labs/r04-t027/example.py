#!/usr/bin/env python3
"""
Module02 Applied Lab R04-T027: Model Manifest Selection — Worked Example with Checks

Contract:
- Fixture A needs RAM 4 GB / context 2048 tokens.
- Fixture B needs RAM 8 GB / context 4096 tokens.
- Budget: RAM 6 GB available, requested context 1024 tokens.
- Result: Admits only Fixture A; Fixture B is excluded (RAM requirement exceeds budget).
- Values are invented teaching fixtures, not claims about the named real models.

Focus:
- Publish a fully narrated, step-by-step worked input-to-output explanation.
- Execute the exact worked example as a regression test to guard against drift.

Scope & Simplifications:
- Uses local synthetic parameter fixtures for educational illustration.
- No model weight downloads, GPU, cloud APIs, or physical hardware required.
- Real-world selection also considers quantisation format, driver version,
  accelerator type, concurrent session limits, and runtime memory overhead,
  none of which are simulated here.
"""

from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class ModelManifestEntry:
    """A single entry in the synthetic model manifest."""
    model_id: str
    display_name: str
    min_ram_gb: float
    max_context_tokens: int
    family: str = "Synthetic-Phi-Fixture"


# ---------------------------------------------------------------------------
# Canonical teaching fixtures (R04-T027)
# ---------------------------------------------------------------------------
FIXTURE_A = ModelManifestEntry(
    model_id="fixture-a",
    display_name="Fixture A (Teaching Mock)",
    min_ram_gb=4.0,
    max_context_tokens=2048,
)
FIXTURE_B = ModelManifestEntry(
    model_id="fixture-b",
    display_name="Fixture B (Teaching Mock)",
    min_ram_gb=8.0,
    max_context_tokens=4096,
)
CANONICAL_MANIFEST: List[ModelManifestEntry] = [FIXTURE_A, FIXTURE_B]

CANONICAL_RAM_BUDGET_GB: float = 6.0
CANONICAL_REQUESTED_CONTEXT: int = 1024


# ---------------------------------------------------------------------------
# Selection logic
# ---------------------------------------------------------------------------
def select_eligible(
    manifest: List[ModelManifestEntry],
    ram_budget_gb: float,
    requested_context_tokens: int,
) -> Dict[str, Any]:
    """
    Evaluates each manifest entry against two hard constraints:
      1. min_ram_gb  <= ram_budget_gb          (device has enough RAM)
      2. max_context_tokens >= requested_context_tokens  (model window is large enough)

    Returns a dict with:
      - eligible_ids   : list of admitted model IDs
      - excluded       : {model_id: [reason_strings]}
      - worked_steps   : ordered list of step explanations (the worked example narrative)
    """
    eligible: List[ModelManifestEntry] = []
    excluded: Dict[str, List[str]] = {}
    worked_steps: List[str] = []

    worked_steps.append(
        f"Inputs: RAM budget = {ram_budget_gb} GB, "
        f"requested context = {requested_context_tokens} tokens, "
        f"manifest size = {len(manifest)} entries."
    )

    for entry in manifest:
        worked_steps.append(
            f"\nEvaluating '{entry.model_id}' "
            f"(min_ram={entry.min_ram_gb} GB, max_ctx={entry.max_context_tokens}):"
        )
        reasons: List[str] = []

        # Constraint 1: RAM
        if entry.min_ram_gb > ram_budget_gb:
            msg = (
                f"  FAIL RAM   : model needs {entry.min_ram_gb} GB "
                f"> budget {ram_budget_gb} GB"
            )
            worked_steps.append(msg)
            reasons.append(
                f"RAM requirement ({entry.min_ram_gb} GB) exceeds budget ({ram_budget_gb} GB)"
            )
        else:
            worked_steps.append(
                f"  PASS RAM   : model needs {entry.min_ram_gb} GB "
                f"<= budget {ram_budget_gb} GB"
            )

        # Constraint 2: Context
        if entry.max_context_tokens < requested_context_tokens:
            msg = (
                f"  FAIL CTX   : model window {entry.max_context_tokens} tokens "
                f"< requested {requested_context_tokens} tokens"
            )
            worked_steps.append(msg)
            reasons.append(
                f"Context capacity ({entry.max_context_tokens} tokens) "
                f"< requested ({requested_context_tokens} tokens)"
            )
        else:
            worked_steps.append(
                f"  PASS CTX   : model window {entry.max_context_tokens} tokens "
                f">= requested {requested_context_tokens} tokens"
            )

        if reasons:
            excluded[entry.model_id] = reasons
            worked_steps.append(f"  => EXCLUDED: {'; '.join(reasons)}")
        else:
            eligible.append(entry)
            worked_steps.append(f"  => ADMITTED")

    worked_steps.append(
        f"\nResult: admitted={[m.model_id for m in eligible]}, "
        f"excluded={list(excluded.keys())}"
    )
    return {
        "eligible_ids": [m.model_id for m in eligible],
        "eligible_models": eligible,
        "excluded": excluded,
        "worked_steps": worked_steps,
    }


def run_canonical_scenario() -> Dict[str, Any]:
    """Convenience wrapper that runs the canonical R04-T027 scenario."""
    return select_eligible(
        CANONICAL_MANIFEST,
        CANONICAL_RAM_BUDGET_GB,
        CANONICAL_REQUESTED_CONTEXT,
    )


# ---------------------------------------------------------------------------
# Regression snapshot (the worked example executed as exact expected values)
# ---------------------------------------------------------------------------
REGRESSION_EXPECTED: Dict[str, Any] = {
    "eligible_ids": ["fixture-a"],
    "excluded_ids": ["fixture-b"],
    "fixture_b_ram_reason_fragment": "RAM requirement (8.0 GB) exceeds budget (6.0 GB)",
}


def assert_regression(result: Dict[str, Any]) -> None:
    """
    Asserts that the canonical scenario output exactly matches the
    published expected values.  Raises AssertionError on mismatch.
    """
    assert result["eligible_ids"] == REGRESSION_EXPECTED["eligible_ids"], (
        f"Eligible mismatch: got {result['eligible_ids']}, "
        f"expected {REGRESSION_EXPECTED['eligible_ids']}"
    )
    assert list(result["excluded"].keys()) == REGRESSION_EXPECTED["excluded_ids"], (
        f"Excluded mismatch: got {list(result['excluded'].keys())}, "
        f"expected {REGRESSION_EXPECTED['excluded_ids']}"
    )
    fragment = REGRESSION_EXPECTED["fixture_b_ram_reason_fragment"]
    reasons_b = result["excluded"].get("fixture-b", [])
    assert any(fragment in r for r in reasons_b), (
        f"Expected Fixture B failure reason to contain '{fragment}', "
        f"got: {reasons_b}"
    )


def run_demo() -> None:
    """CLI demo: prints the full worked example narrative then regression result."""
    print("=" * 70)
    print("R04-T027: Model Manifest Selection — Worked Example with Checks")
    print("Teaching Mock: Synthetic fixtures, not official Phi benchmarks.")
    print("=" * 70)

    result = run_canonical_scenario()

    print("\n--- Step-by-Step Worked Explanation ---")
    for step in result["worked_steps"]:
        print(step)

    print("\n--- Regression Check ---")
    try:
        assert_regression(result)
        print("PASS  Regression check: all outputs match published expected values.")
    except AssertionError as exc:
        print(f"FAIL  Regression check: {exc}")
        raise


if __name__ == "__main__":
    run_demo()
