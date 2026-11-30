#!/usr/bin/env python3
"""Local simulation of capability negotiation and pre-dispatch gating.

Extends Module08/04.CuttingEdgeModels.md with a standard-library-only local
fixture demonstrating:
1. A correct single-function baseline (`invoke_session_baseline`).
2. A refactored design extracting one named responsibility
   (`CapabilityNegotiator`) while preserving the exact invocation contract and
   pre-dispatch gating semantics (`SessionDispatcher` /
   `invoke_session_refactored`).
3. An equivalence harness (`verify_before_after_equivalence`) proving identical
   outputs and dispatch side-effects across normal, boundary, and failure cases.

This module uses small in-memory fixtures and a mock dispatcher; it does not
connect to Chainlit, Foundry Local, an LLM runtime, or any network service.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from typing import Any, Callable, Dict, FrozenSet, Iterable, List, Optional, Sequence, Tuple

DispatcherFn = Callable[[str, Dict[str, Any]], Dict[str, Any]]

DEFAULT_CLIENT_CAPABILITIES: Tuple[str, ...] = ("tools", "resources")
DEFAULT_SERVER_CAPABILITIES: Tuple[str, ...] = ("tools", "prompts")


def _validate_capability_name(capability: Any, label: str = "capability") -> str:
    """Validate and return a clean capability identifier."""
    if not isinstance(capability, str):
        raise ValueError(f"{label} must be a non-empty string, got {type(capability).__name__}.")
    if not capability or capability.strip() != capability or not capability.strip():
        raise ValueError(
            f"{label} must be a non-empty string without leading/trailing whitespace: {capability!r}."
        )
    return capability


def _normalize_capabilities(raw: Iterable[str], role: str) -> FrozenSet[str]:
    """Validate and normalize an iterable of capability names into a frozenset."""
    if isinstance(raw, (str, bytes)):
        raise ValueError(f"{role} capabilities must be a collection of strings, not {type(raw).__name__}.")
    items: List[str] = []
    for entry in raw:
        items.append(_validate_capability_name(entry, label=f"{role} capability"))
    return frozenset(items)


def _default_mock_dispatcher(capability: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministic in-process mock handler simulating local tool/feature execution."""
    return {
        "simulated": True,
        "handled_capability": capability,
        "echo_payload": dict(payload),
    }


def _build_result_envelope(
    *,
    status: str,
    dispatched: bool,
    requested_capability: str,
    client_set: FrozenSet[str],
    server_set: FrozenSet[str],
    negotiated: Sequence[str],
    error_code: Optional[str],
    reason: Optional[str],
    result: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """Construct the canonical response contract shared by baseline and refactor."""
    return {
        "status": status,
        "dispatched": dispatched,
        "requested_capability": requested_capability,
        "client_capabilities": sorted(client_set),
        "server_capabilities": sorted(server_set),
        "negotiated_capabilities": list(negotiated),
        "error_code": error_code,
        "reason": reason,
        "result": result,
    }


def invoke_session_baseline(
    client_capabilities: Iterable[str],
    server_capabilities: Iterable[str],
    capability: str,
    payload: Optional[Dict[str, Any]] = None,
    dispatcher: Optional[DispatcherFn] = None,
) -> Dict[str, Any]:
    """Baseline implementation combining negotiation, gating, and dispatch."""
    client_set = _normalize_capabilities(client_capabilities, "client")
    server_set = _normalize_capabilities(server_capabilities, "server")
    requested = _validate_capability_name(capability, label="requested capability")
    request_payload = dict(payload) if payload is not None else {}
    if not isinstance(request_payload, dict):
        raise ValueError("payload must be a mapping or None.")

    negotiated_set = client_set & server_set
    negotiated_sorted = sorted(negotiated_set)

    if requested not in negotiated_set:
        return _build_result_envelope(
            status="rejected",
            dispatched=False,
            requested_capability=requested,
            client_set=client_set,
            server_set=server_set,
            negotiated=negotiated_sorted,
            error_code="CAPABILITY_NOT_NEGOTIATED",
            reason=(
                f"Capability '{requested}' was not negotiated "
                f"(negotiated={negotiated_sorted})."
            ),
            result=None,
        )

    handler = dispatcher if dispatcher is not None else _default_mock_dispatcher
    handler_result = handler(requested, request_payload)
    return _build_result_envelope(
        status="ok",
        dispatched=True,
        requested_capability=requested,
        client_set=client_set,
        server_set=server_set,
        negotiated=negotiated_sorted,
        error_code=None,
        reason=None,
        result=handler_result,
    )


@dataclass(frozen=True)
class AuthorizationDecision:
    """Result of evaluating a capability invocation against negotiated capabilities."""

    allowed: bool
    requested_capability: str
    negotiated_capabilities: Tuple[str, ...]
    error_code: Optional[str] = None
    reason: Optional[str] = None


class CapabilityNegotiator:
    """Extracted responsibility: capability intersection and pre-dispatch gating."""

    def __init__(
        self,
        client_capabilities: Iterable[str],
        server_capabilities: Iterable[str],
    ) -> None:
        self._client_set = _normalize_capabilities(client_capabilities, "client")
        self._server_set = _normalize_capabilities(server_capabilities, "server")
        self._negotiated_set = self._client_set & self._server_set
        self._negotiated_sorted = tuple(sorted(self._negotiated_set))

    @property
    def client_capabilities(self) -> Tuple[str, ...]:
        return tuple(sorted(self._client_set))

    @property
    def server_capabilities(self) -> Tuple[str, ...]:
        return tuple(sorted(self._server_set))

    @property
    def negotiated_capabilities(self) -> Tuple[str, ...]:
        return self._negotiated_sorted

    def authorize(self, capability: str) -> AuthorizationDecision:
        """Check whether `capability` is in the negotiated intersection."""
        requested = _validate_capability_name(capability, label="requested capability")
        if requested not in self._negotiated_set:
            negotiated_list = list(self._negotiated_sorted)
            return AuthorizationDecision(
                allowed=False,
                requested_capability=requested,
                negotiated_capabilities=self._negotiated_sorted,
                error_code="CAPABILITY_NOT_NEGOTIATED",
                reason=(
                    f"Capability '{requested}' was not negotiated "
                    f"(negotiated={negotiated_list})."
                ),
            )
        return AuthorizationDecision(
            allowed=True,
            requested_capability=requested,
            negotiated_capabilities=self._negotiated_sorted,
        )


class SessionDispatcher:
    """Refactored session dispatcher delegating gating to `CapabilityNegotiator`."""

    def __init__(
        self,
        negotiator: CapabilityNegotiator,
        dispatcher: Optional[DispatcherFn] = None,
    ) -> None:
        self._negotiator = negotiator
        self._dispatcher = dispatcher if dispatcher is not None else _default_mock_dispatcher

    def invoke(
        self,
        capability: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Authorize via `CapabilityNegotiator` before invoking the backend handler."""
        request_payload = dict(payload) if payload is not None else {}
        decision = self._negotiator.authorize(capability)
        if not decision.allowed:
            return _build_result_envelope(
                status="rejected",
                dispatched=False,
                requested_capability=decision.requested_capability,
                client_set=frozenset(self._negotiator.client_capabilities),
                server_set=frozenset(self._negotiator.server_capabilities),
                negotiated=decision.negotiated_capabilities,
                error_code=decision.error_code,
                reason=decision.reason,
                result=None,
            )

        handler_result = self._dispatcher(decision.requested_capability, request_payload)
        return _build_result_envelope(
            status="ok",
            dispatched=True,
            requested_capability=decision.requested_capability,
            client_set=frozenset(self._negotiator.client_capabilities),
            server_set=frozenset(self._negotiator.server_capabilities),
            negotiated=decision.negotiated_capabilities,
            error_code=None,
            reason=None,
            result=handler_result,
        )


def invoke_session_refactored(
    client_capabilities: Iterable[str],
    server_capabilities: Iterable[str],
    capability: str,
    payload: Optional[Dict[str, Any]] = None,
    dispatcher: Optional[DispatcherFn] = None,
) -> Dict[str, Any]:
    """Refactored entry point with the same contract as `invoke_session_baseline`."""
    negotiator = CapabilityNegotiator(client_capabilities, server_capabilities)
    session = SessionDispatcher(negotiator=negotiator, dispatcher=dispatcher)
    return session.invoke(capability, payload=payload)


DEFAULT_EQUIVALENCE_SCENARIOS: Tuple[Dict[str, Any], ...] = (
    {
        "name": "normal_negotiated_tools",
        "client_capabilities": ["tools", "resources"],
        "server_capabilities": ["tools", "prompts"],
        "capability": "tools",
        "payload": {"name": "search_docs", "query": "chainlit streaming"},
        "expected_status": "ok",
        "expected_dispatched": True,
        "expected_negotiated": ["tools"],
    },
    {
        "name": "rejected_client_only_resources",
        "client_capabilities": ["tools", "resources"],
        "server_capabilities": ["tools", "prompts"],
        "capability": "resources",
        "payload": {"uri": "local://notes.md"},
        "expected_status": "rejected",
        "expected_dispatched": False,
        "expected_negotiated": ["tools"],
    },
    {
        "name": "rejected_server_only_prompts",
        "client_capabilities": ["tools", "resources"],
        "server_capabilities": ["tools", "prompts"],
        "capability": "prompts",
        "payload": {"template": "summary"},
        "expected_status": "rejected",
        "expected_dispatched": False,
        "expected_negotiated": ["tools"],
    },
    {
        "name": "rejected_unlisted_sampling",
        "client_capabilities": ["tools", "resources"],
        "server_capabilities": ["tools", "prompts"],
        "capability": "sampling",
        "payload": {},
        "expected_status": "rejected",
        "expected_dispatched": False,
        "expected_negotiated": ["tools"],
    },
    {
        "name": "boundary_single_matching_set",
        "client_capabilities": ["tools"],
        "server_capabilities": ["tools"],
        "capability": "tools",
        "payload": {"ping": True},
        "expected_status": "ok",
        "expected_dispatched": True,
        "expected_negotiated": ["tools"],
    },
    {
        "name": "boundary_disjoint_sets",
        "client_capabilities": ["resources"],
        "server_capabilities": ["prompts"],
        "capability": "resources",
        "payload": {},
        "expected_status": "rejected",
        "expected_dispatched": False,
        "expected_negotiated": [],
    },
    {
        "name": "boundary_empty_client_set",
        "client_capabilities": [],
        "server_capabilities": ["tools", "prompts"],
        "capability": "tools",
        "payload": {},
        "expected_status": "rejected",
        "expected_dispatched": False,
        "expected_negotiated": [],
    },
)


def verify_before_after_equivalence(
    scenarios: Sequence[Dict[str, Any]] = DEFAULT_EQUIVALENCE_SCENARIOS,
) -> Dict[str, Any]:
    """Run baseline and refactored implementations on identical scenarios and compare."""
    results: List[Dict[str, Any]] = []
    all_equivalent = True

    for scenario in scenarios:
        baseline_calls: List[Tuple[str, Dict[str, Any]]] = []
        refactored_calls: List[Tuple[str, Dict[str, Any]]] = []

        def baseline_spy(cap: str, data: Dict[str, Any]) -> Dict[str, Any]:
            baseline_calls.append((cap, dict(data)))
            return _default_mock_dispatcher(cap, data)

        def refactored_spy(cap: str, data: Dict[str, Any]) -> Dict[str, Any]:
            refactored_calls.append((cap, dict(data)))
            return _default_mock_dispatcher(cap, data)

        baseline_out = invoke_session_baseline(
            scenario["client_capabilities"],
            scenario["server_capabilities"],
            scenario["capability"],
            payload=scenario.get("payload"),
            dispatcher=baseline_spy,
        )
        refactored_out = invoke_session_refactored(
            scenario["client_capabilities"],
            scenario["server_capabilities"],
            scenario["capability"],
            payload=scenario.get("payload"),
            dispatcher=refactored_spy,
        )

        outputs_match = baseline_out == refactored_out
        side_effects_match = baseline_calls == refactored_calls
        expected_status_match = baseline_out["status"] == scenario["expected_status"]
        expected_dispatch_match = baseline_out["dispatched"] == scenario["expected_dispatched"]
        expected_negotiated_match = (
            baseline_out["negotiated_capabilities"] == scenario["expected_negotiated"]
        )
        gate_invariant_ok = (len(baseline_calls) == (1 if scenario["expected_dispatched"] else 0))

        passed = all(
            [
                outputs_match,
                side_effects_match,
                expected_status_match,
                expected_dispatch_match,
                expected_negotiated_match,
                gate_invariant_ok,
            ]
        )
        if not passed:
            all_equivalent = False

        results.append(
            {
                "name": scenario["name"],
                "passed": passed,
                "outputs_match": outputs_match,
                "side_effects_match": side_effects_match,
                "baseline_dispatch_count": len(baseline_calls),
                "refactored_dispatch_count": len(refactored_calls),
                "baseline_output": baseline_out,
                "refactored_output": refactored_out,
            }
        )

    return {
        "all_equivalent": all_equivalent,
        "scenario_count": len(results),
        "passed_count": sum(1 for item in results if item["passed"]),
        "scenarios": results,
    }


def _parse_csv(value: str) -> List[str]:
    if value == "":
        return []
    return [part for part in value.split(",")]


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Local capability negotiation and pre-dispatch gating simulation."
    )
    parser.add_argument(
        "--client",
        default=",".join(DEFAULT_CLIENT_CAPABILITIES),
        help="Comma-separated client capabilities (default: tools,resources).",
    )
    parser.add_argument(
        "--server",
        default=",".join(DEFAULT_SERVER_CAPABILITIES),
        help="Comma-separated server capabilities (default: tools,prompts).",
    )
    parser.add_argument(
        "--call",
        default=None,
        help="Capability to invoke (e.g., tools or resources). Omit to run equivalence suite.",
    )
    parser.add_argument(
        "--payload-json",
        default='{"name": "echo", "text": "hello"}',
        help="JSON object payload for the capability invocation.",
    )
    parser.add_argument(
        "--impl",
        choices=("both", "baseline", "refactored"),
        default="both",
        help="Which implementation to invoke (default: both).",
    )
    parser.add_argument(
        "--verify-equivalence",
        action="store_true",
        help="Run before/after equivalence checks across normal, boundary, and failure fixtures.",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        client_caps = _parse_csv(args.client)
        server_caps = _parse_csv(args.server)
        payload = json.loads(args.payload_json)
        if not isinstance(payload, dict):
            raise ValueError("--payload-json must decode to a JSON object.")

        if args.verify_equivalence or args.call is None:
            report = verify_before_after_equivalence()
            print(json.dumps(report, indent=2))
            return 0 if report["all_equivalent"] else 1

        if args.impl == "baseline":
            out = invoke_session_baseline(client_caps, server_caps, args.call, payload=payload)
            print(json.dumps(out, indent=2))
            return 0 if out["status"] == "ok" else 2

        if args.impl == "refactored":
            out = invoke_session_refactored(client_caps, server_caps, args.call, payload=payload)
            print(json.dumps(out, indent=2))
            return 0 if out["status"] == "ok" else 2

        baseline_out = invoke_session_baseline(client_caps, server_caps, args.call, payload=payload)
        refactored_out = invoke_session_refactored(client_caps, server_caps, args.call, payload=payload)
        equivalent = baseline_out == refactored_out
        combined = {
            "equivalent": equivalent,
            "baseline": baseline_out,
            "refactored": refactored_out,
        }
        print(json.dumps(combined, indent=2))
        if not equivalent:
            return 1
        return 0 if refactored_out["status"] == "ok" else 2
    except (ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "error", "error_code": "INVALID_INPUT", "reason": str(exc)}, indent=2), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
