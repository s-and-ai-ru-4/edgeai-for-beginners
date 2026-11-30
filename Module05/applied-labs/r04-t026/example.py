#!/usr/bin/env python3
"""
Module05 Applied Lab R04-T026: Trainable-Parameter Accounting — Refactor the Teaching Example

Contract:
- Named parameter manifest: {'encoder': 100, 'head': 20}
- Freeze rule prefix: ['encoder']
- Result: total=120, trainable=20, frozen=100
- Unmatched freeze prefix (e.g. 'decoder') is detected and reported.

Focus:
- Implement a correct baseline implementation.
- Extract one named responsibility: `PrefixFreezeMatcher` (encapsulating prefix rule evaluation & match tracking).
- Keep the exact same contract and prove before/after equivalence on all fixtures.

Scope & Simplifications notice:
- Uses synthetic parameter counts and names for educational illustration.
- Does not download model weights, allocate GPU VRAM, or execute PyTorch/CUDA kernels.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Set, Tuple


@dataclass(frozen=True)
class ParameterEntry:
    """Represents a named parameter block in the model manifest."""
    name: str
    count: int


# Canonical fixtures specified in R04-T026
CANONICAL_MANIFEST: List[ParameterEntry] = [
    ParameterEntry(name="encoder", count=100),
    ParameterEntry(name="head", count=20),
]
CANONICAL_FREEZE_PREFIXES: List[str] = ["encoder"]


# ==============================================================================
# 1. Monolithic Baseline Implementation
# ==============================================================================

def baseline_parameter_accounting(
    manifest: List[ParameterEntry],
    freeze_prefixes: List[str],
) -> Dict[str, Any]:
    """
    Monolithic Baseline:
    Combines rule matching, unmatched prefix discovery, and parameter aggregation
    in a single function.
    """
    total = 0
    trainable = 0
    frozen = 0
    matched_prefixes: Set[str] = set()
    parameter_breakdown: List[Dict[str, Any]] = []

    for entry in manifest:
        total += entry.count
        is_frozen = False
        for prefix in freeze_prefixes:
            if entry.name.startswith(prefix):
                is_frozen = True
                matched_prefixes.add(prefix)
                break

        if is_frozen:
            frozen += entry.count
        else:
            trainable += entry.count

        parameter_breakdown.append({
            "name": entry.name,
            "count": entry.count,
            "trainable": not is_frozen,
        })

    unmatched = [p for p in freeze_prefixes if p not in matched_prefixes]

    return {
        "total_parameters": total,
        "trainable_parameters": trainable,
        "frozen_parameters": frozen,
        "unmatched_prefixes": unmatched,
        "parameter_breakdown": parameter_breakdown,
    }


# ==============================================================================
# 2. Refactored Implementation (Extracted Responsibility: PrefixFreezeMatcher)
# ==============================================================================

class PrefixFreezeMatcher:
    """
    Extracted Responsibility:
    Encapsulates prefix-based freeze rule matching and match-telemetry tracking.
    Isolates rule-matching logic from parameter aggregation.
    """

    def __init__(self, prefixes: List[str]):
        self._prefixes: List[str] = list(prefixes)
        self._matched_prefixes: Set[str] = set()

    def is_frozen(self, param_name: str) -> bool:
        """
        Determines whether a parameter name matches any freeze prefix.
        Records matched prefixes to enable detection of unused rules.
        """
        for prefix in self._prefixes:
            if param_name.startswith(prefix):
                self._matched_prefixes.add(prefix)
                return True
        return False

    def get_unmatched_prefixes(self) -> List[str]:
        """Returns prefixes that did not match any evaluated parameter name."""
        return [p for p in self._prefixes if p not in self._matched_prefixes]


class ParameterAccountingEngine:
    """
    Refactored Accounting Engine:
    Delegates prefix filtering to PrefixFreezeMatcher, focusing solely on
    parameter aggregation and reporting.
    """

    def __init__(self, matcher: PrefixFreezeMatcher):
        self.matcher = matcher

    def compute(self, manifest: List[ParameterEntry]) -> Dict[str, Any]:
        total = 0
        trainable = 0
        frozen = 0
        parameter_breakdown: List[Dict[str, Any]] = []

        for entry in manifest:
            total += entry.count
            is_frozen = self.matcher.is_frozen(entry.name)
            if is_frozen:
                frozen += entry.count
            else:
                trainable += entry.count

            parameter_breakdown.append({
                "name": entry.name,
                "count": entry.count,
                "trainable": not is_frozen,
            })

        return {
            "total_parameters": total,
            "trainable_parameters": trainable,
            "frozen_parameters": frozen,
            "unmatched_prefixes": self.matcher.get_unmatched_prefixes(),
            "parameter_breakdown": parameter_breakdown,
        }


def refactored_parameter_accounting(
    manifest: List[ParameterEntry],
    freeze_prefixes: List[str],
) -> Dict[str, Any]:
    """Top-level convenience facade maintaining backward compatibility with the baseline."""
    matcher = PrefixFreezeMatcher(freeze_prefixes)
    engine = ParameterAccountingEngine(matcher)
    return engine.compute(manifest)


# ==============================================================================
# 3. Equivalence Verification
# ==============================================================================

def verify_equivalence(
    manifest: List[ParameterEntry],
    freeze_prefixes: List[str],
) -> Tuple[bool, Dict[str, Any], Dict[str, Any]]:
    """
    Executes both the Baseline and Refactored implementations on identical inputs,
    asserting 100% equivalence across all outputs and metrics.
    """
    baseline_result = baseline_parameter_accounting(manifest, freeze_prefixes)
    refactored_result = refactored_parameter_accounting(manifest, freeze_prefixes)

    is_equivalent = baseline_result == refactored_result
    return is_equivalent, baseline_result, refactored_result


def run_demo() -> None:
    """Runs the canonical scenario and reports equivalence and unmatched prefix detection."""
    print("======================================================================")
    print("R04-T026: Trainable-Parameter Accounting — Refactoring Demo")
    print("Teaching Mock: Local parameter accounting without model weight downloads.")
    print("======================================================================")

    # Scenario 1: Canonical contract
    print("--- Scenario 1: Canonical Contract (encoder frozen) ---")
    eq1, base1, ref1 = verify_equivalence(CANONICAL_MANIFEST, CANONICAL_FREEZE_PREFIXES)
    print(f"Manifest: {[f'{e.name}:{e.count}' for e in CANONICAL_MANIFEST]}")
    print(f"Freeze Prefixes: {CANONICAL_FREEZE_PREFIXES}")
    print(f"Total Parameters:     {ref1['total_parameters']}")
    print(f"Trainable Parameters: {ref1['trainable_parameters']}")
    print(f"Frozen Parameters:    {ref1['frozen_parameters']}")
    print(f"Unmatched Prefixes:   {ref1['unmatched_prefixes']}")
    print(f"Before/After Equivalence: {eq1}\n")

    # Scenario 2: Unmatched freeze prefix reporting
    print("--- Scenario 2: Unmatched Freeze Prefix Detection ---")
    prefixes_with_typo = ["encoder", "decoder"]
    eq2, base2, ref2 = verify_equivalence(CANONICAL_MANIFEST, prefixes_with_typo)
    print(f"Freeze Prefixes: {prefixes_with_typo}")
    print(f"Total Parameters:     {ref2['total_parameters']}")
    print(f"Trainable Parameters: {ref2['trainable_parameters']}")
    print(f"Unmatched Prefixes:   {ref2['unmatched_prefixes']} (Correctly reported!)")
    print(f"Before/After Equivalence: {eq2}")


if __name__ == "__main__":
    run_demo()
