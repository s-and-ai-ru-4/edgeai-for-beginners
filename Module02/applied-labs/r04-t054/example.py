"""Model-manifest selection with an offline service adapter (R04-T054).

Extends "Section 5: Microsoft Mu Model Fundamentals"
(Module02/05.mumodel.md) with a small, runnable illustration of a
decision a real on-device AI host has to make: given a device's RAM
budget and the context length an application wants, which candidate
models in a manifest are actually eligible to load, and why were the
others excluded?

Status: TESTED, REAL EXECUTION. This module runs entirely on the
Python standard library, offline, with no network access and no real
model manifest service. It makes no claim about Mu, any other real
model's actual RAM or context requirements, or real hardware behavior
(latency, NPU availability, etc.) - the two fixture entries below are
invented teaching data, not a claim about any shipped model.

Design: the "external dependency" (a service that would, in a real
system, be reached over a network to fetch a model manifest) is put
behind the `ModelManifestProvider` callable interface. This lab
supplies exactly one concrete adapter, `LocalSyntheticManifestAdapter`,
which is deterministic and returns the same two fixed entries every
call. See the "What the mock does not establish" section below and in
README.md for what this adapter does *not* prove about a real service.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Tuple


@dataclass(frozen=True)
class ModelManifestEntry:
    """One candidate model's resource requirements, as reported by a manifest."""

    name: str
    required_ram_gb: float
    max_context: int


class ModelManifestProvider(ABC):
    """Callable interface standing in for an external manifest service.

    A real implementation would fetch this list over a network (e.g.
    from a model catalog service). Code that selects eligible models
    should depend only on this interface, never on how the manifest was
    obtained.
    """

    @abstractmethod
    def get_manifest(self) -> List[ModelManifestEntry]:
        """Return the list of candidate model manifest entries."""
        raise NotImplementedError


class LocalSyntheticManifestAdapter(ModelManifestProvider):
    """Deterministic, offline stand-in for a real manifest service.

    What the mock does not establish:
      - Network latency, timeouts, or partial/slow responses.
      - Service availability, outages, or retry behavior.
      - Authentication, authorization, or rate limiting.
      - Manifest freshness, caching, or version negotiation.
      - Concurrent-request or multi-client behavior.
      - Any real model's actual RAM or context requirements - the two
        fixture entries are invented teaching values.

    What it does establish: given a fixed, known manifest, the
    selection logic in `select_eligible_models` behaves deterministically
    and is fully testable without any of the above.
    """

    def get_manifest(self) -> List[ModelManifestEntry]:
        return [
            ModelManifestEntry(name="Fixture A", required_ram_gb=4.0, max_context=2048),
            ModelManifestEntry(name="Fixture B", required_ram_gb=8.0, max_context=4096),
        ]


@dataclass(frozen=True)
class SelectionResult:
    """Outcome of selecting eligible models from a manifest."""

    eligible: List[ModelManifestEntry]
    excluded: List[Tuple[ModelManifestEntry, str]]


def select_eligible_models(
    provider: ModelManifestProvider,
    ram_budget_gb: float,
    requested_context: int,
) -> SelectionResult:
    """Select manifest entries that fit a RAM budget and context need.

    An entry is eligible only if BOTH hold:
      - `entry.required_ram_gb <= ram_budget_gb`
      - `entry.max_context >= requested_context`

    Excluded entries are returned alongside a human-readable reason
    (or reasons, joined with "; ") explaining which condition(s) failed.

    Raises:
        ValueError: if `ram_budget_gb` or `requested_context` is not
            strictly positive.
    """
    if ram_budget_gb <= 0:
        raise ValueError("ram_budget_gb must be a positive number")
    if requested_context <= 0:
        raise ValueError("requested_context must be a positive integer")

    manifest = provider.get_manifest()
    eligible: List[ModelManifestEntry] = []
    excluded: List[Tuple[ModelManifestEntry, str]] = []

    for entry in manifest:
        reasons = []
        if entry.required_ram_gb > ram_budget_gb:
            reasons.append(
                f"requires {entry.required_ram_gb}GB RAM, budget is {ram_budget_gb}GB"
            )
        if entry.max_context < requested_context:
            reasons.append(
                f"max context {entry.max_context} < requested {requested_context}"
            )

        if reasons:
            excluded.append((entry, "; ".join(reasons)))
        else:
            eligible.append(entry)

    return SelectionResult(eligible=eligible, excluded=excluded)


def _demo() -> None:
    """Small runnable demonstration matching the lesson's fixture."""
    provider = LocalSyntheticManifestAdapter()
    ram_budget_gb = 6.0
    requested_context = 1024

    print(
        f"Selecting with ram_budget_gb={ram_budget_gb}, "
        f"requested_context={requested_context}"
    )
    result = select_eligible_models(provider, ram_budget_gb, requested_context)

    print("\nEligible:")
    for entry in result.eligible:
        print(f"  {entry.name}: {entry.required_ram_gb}GB RAM, context {entry.max_context}")

    print("\nExcluded:")
    for entry, reason in result.excluded:
        print(f"  {entry.name}: {reason}")

    print("\nFailure case: a nonpositive RAM budget is rejected")
    try:
        select_eligible_models(provider, 0.0, requested_context)
    except ValueError as exc:
        print(f"  select_eligible_models(provider, 0.0, {requested_context}) raised ValueError: {exc}")


if __name__ == "__main__":
    _demo()
