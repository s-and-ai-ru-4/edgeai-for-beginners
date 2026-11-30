#!/usr/bin/env python3
"""
Module08 Applied Lab R04-T024: Capability Negotiation - Invariant and State Trace

Contract:
- Client capabilities: {'tools', 'resources'}
- Server capabilities: {'tools', 'prompts'}
- Negotiated capabilities: Client intersect Server -> {'tools'}
- Invocation of 'resources' is rejected before dispatch.
- Invocation of 'tools' is accepted and dispatched.

Focus:
- Record intermediate states after each lifecycle step (Init -> Negotiate -> Pre-Dispatch -> Dispatch/Reject).
- Maintain and verify invariants linking intermediate states to the final execution output.

Scope & Simplifications notice:
- Uses small local synthetic fixtures and in-memory session mocks for teaching purposes.
- Does not connect to live Azure AI Foundry, OpenAI APIs, or physical hardware devices.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple


class SessionPhase(str, Enum):
    INITIALIZED = "INITIALIZED"
    NEGOTIATED = "NEGOTIATED"
    PRE_DISPATCH_VALIDATED = "PRE_DISPATCH_VALIDATED"
    DISPATCHED = "DISPATCHED"
    REJECTED = "REJECTED"


@dataclass
class StateSnapshot:
    """Captures a snapshot of the session state at a specific step."""
    step: int
    phase: SessionPhase
    client_capabilities: Set[str]
    server_capabilities: Set[str]
    negotiated_capabilities: Optional[Set[str]]
    active_request: Optional[str]
    dispatched_count: int
    message: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step": self.step,
            "phase": self.phase.value,
            "client_capabilities": sorted(list(self.client_capabilities)),
            "server_capabilities": sorted(list(self.server_capabilities)),
            "negotiated_capabilities": (
                sorted(list(self.negotiated_capabilities))
                if self.negotiated_capabilities is not None
                else None
            ),
            "active_request": self.active_request,
            "dispatched_count": self.dispatched_count,
            "message": self.message,
        }


class CapabilityNotNegotiatedError(Exception):
    """Raised when an operation attempts to invoke a capability not negotiated."""
    pass


class CapabilityNegotiationSession:
    """
    Manages client-server capability discovery, intersection negotiation,
    pre-dispatch feature gating, and detailed state tracing.
    """

    def __init__(self, client_capabilities: Set[str], server_capabilities: Set[str]):
        self.client_capabilities: Set[str] = set(client_capabilities)
        self.server_capabilities: Set[str] = set(server_capabilities)
        self.negotiated_capabilities: Optional[Set[str]] = None
        self.dispatched_calls: List[Dict[str, Any]] = []
        self.state_trace: List[StateSnapshot] = []
        self._step_counter: int = 0

        self._record_state(
            phase=SessionPhase.INITIALIZED,
            active_request=None,
            message="Session initialized with client and server capability declarations."
        )

    def _record_state(
        self,
        phase: SessionPhase,
        active_request: Optional[str],
        message: str
    ) -> StateSnapshot:
        self._step_counter += 1
        snapshot = StateSnapshot(
            step=self._step_counter,
            phase=phase,
            client_capabilities=set(self.client_capabilities),
            server_capabilities=set(self.server_capabilities),
            negotiated_capabilities=(
                set(self.negotiated_capabilities)
                if self.negotiated_capabilities is not None
                else None
            ),
            active_request=active_request,
            dispatched_count=len(self.dispatched_calls),
            message=message,
        )
        self.state_trace.append(snapshot)
        return snapshot

    def negotiate(self) -> Set[str]:
        """
        Calculates the mutual capability set (intersection of client and server).
        Records intermediate negotiation state.
        """
        self.negotiated_capabilities = self.client_capabilities.intersection(self.server_capabilities)
        self._record_state(
            phase=SessionPhase.NEGOTIATED,
            active_request=None,
            message=f"Negotiation complete. Mutually supported capabilities: {sorted(list(self.negotiated_capabilities))}"
        )
        return set(self.negotiated_capabilities)

    def dispatch(self, capability: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Attempts to invoke a capability. Performs pre-dispatch gating:
        rejects unnegotiated capabilities before dispatching to the server handler.
        """
        if self.negotiated_capabilities is None:
            raise RuntimeError("Must negotiate capabilities before dispatching requests.")

        payload = payload or {}

        # Pre-dispatch validation step
        if capability not in self.negotiated_capabilities:
            reason = (
                f"Capability '{capability}' was not negotiated. "
                f"Agreed capabilities: {sorted(list(self.negotiated_capabilities))}"
            )
            self._record_state(
                phase=SessionPhase.REJECTED,
                active_request=capability,
                message=f"Pre-dispatch rejection: {reason}"
            )
            return {
                "status": "REJECTED",
                "capability": capability,
                "reason": reason,
                "dispatched": False,
            }

        # Successful pre-dispatch validation & dispatch
        self._record_state(
            phase=SessionPhase.PRE_DISPATCH_VALIDATED,
            active_request=capability,
            message=f"Pre-dispatch check passed for capability '{capability}'."
        )

        call_record = {
            "call_id": len(self.dispatched_calls) + 1,
            "capability": capability,
            "payload": payload,
            "result": f"Executed mock handler for '{capability}'",
        }
        self.dispatched_calls.append(call_record)

        self._record_state(
            phase=SessionPhase.DISPATCHED,
            active_request=capability,
            message=f"Successfully dispatched '{capability}' to handler."
        )

        return {
            "status": "DISPATCHED",
            "capability": capability,
            "result": call_record["result"],
            "dispatched": True,
        }

    def verify_invariants(self) -> Tuple[bool, List[str]]:
        """
        Verifies all formal invariants across the entire state trace:
        1. Intersection Invariant: Once negotiated, negotiated == client & server.
        2. Pre-Dispatch Safety Invariant: Dispatched calls ONLY contain negotiated capabilities.
        3. Step Trace Monotonicity: Steps increment strictly and preserve history.
        """
        violations: List[str] = []

        # Invariant 1: Intersection
        if self.negotiated_capabilities is not None:
            expected_intersection = self.client_capabilities.intersection(self.server_capabilities)
            if self.negotiated_capabilities != expected_intersection:
                violations.append(
                    f"Intersection Invariant Violated: negotiated {self.negotiated_capabilities} "
                    f"!= client & server {expected_intersection}"
                )

        # Invariant 2: Pre-dispatch Safety (No unnegotiated call ever dispatched)
        for record in self.dispatched_calls:
            cap = record["capability"]
            if self.negotiated_capabilities is None or cap not in self.negotiated_capabilities:
                violations.append(
                    f"Pre-Dispatch Safety Invariant Violated: '{cap}' was dispatched without negotiation!"
                )

        # Invariant 3: Trace Monotonicity & Step Integrity
        prev_step = 0
        for snapshot in self.state_trace:
            if snapshot.step != prev_step + 1:
                violations.append(
                    f"Trace Step Invariant Violated: step {snapshot.step} did not strictly follow {prev_step}"
                )
            prev_step = snapshot.step

            # If phase is DISPATCHED, active_request must be in negotiated_capabilities
            if snapshot.phase == SessionPhase.DISPATCHED:
                if (
                    snapshot.negotiated_capabilities is None
                    or snapshot.active_request not in snapshot.negotiated_capabilities
                ):
                    violations.append(
                        f"Trace State Invariant Violated: Phase DISPATCHED recorded for non-negotiated '{snapshot.active_request}'"
                    )

        return (len(violations) == 0, violations)


# Canonical task fixtures specified in R04-T024
CANONICAL_CLIENT_CAPABILITIES: Set[str] = {"tools", "resources"}
CANONICAL_SERVER_CAPABILITIES: Set[str] = {"tools", "prompts"}


def run_canonical_scenario() -> Dict[str, Any]:
    """
    Executes the canonical R04-T024 scenario:
    - Client: {'tools', 'resources'}
    - Server: {'tools', 'prompts'}
    - Negotiates: {'tools'}
    - Invoking 'resources': Rejected before dispatch
    - Invoking 'tools': Dispatched
    """
    session = CapabilityNegotiationSession(
        client_capabilities=CANONICAL_CLIENT_CAPABILITIES,
        server_capabilities=CANONICAL_SERVER_CAPABILITIES,
    )

    negotiated = session.negotiate()
    res_rejected = session.dispatch("resources")
    res_dispatched = session.dispatch("tools")

    invariants_valid, violations = session.verify_invariants()

    return {
        "negotiated": sorted(list(negotiated)),
        "resources_invocation": res_rejected,
        "tools_invocation": res_dispatched,
        "invariants_valid": invariants_valid,
        "violations": violations,
        "state_trace": [s.to_dict() for s in session.state_trace],
        "dispatched_calls": session.dispatched_calls,
    }


def run_demo() -> None:
    """CLI demonstration of capability negotiation and state tracing."""
    print("======================================================================")
    print("R04-T024: Capability Negotiation - Invariant & State Trace Demo")
    print("Teaching Mock: Local synthetic simulation for Azure AI Foundry patterns.")
    print("======================================================================")
    print(f"Client Capabilities: {sorted(list(CANONICAL_CLIENT_CAPABILITIES))}")
    print(f"Server Capabilities: {sorted(list(CANONICAL_SERVER_CAPABILITIES))}\n")

    results = run_canonical_scenario()

    print(f"[*] Negotiated Capabilities: {results['negotiated']}")
    print(f"[*] Invoking 'resources': {results['resources_invocation']['status']} - {results['resources_invocation']['reason']}")
    print(f"[*] Invoking 'tools': {results['tools_invocation']['status']} - {results['tools_invocation']['result']}")
    print(f"[*] Invariants Valid: {results['invariants_valid']}")
    if results['violations']:
        print(f"[!] Violations: {results['violations']}")

    print("\n--- Detailed Intermediate State Trace ---")
    for s in results["state_trace"]:
        print(f"Step {s['step']} [{s['phase']}]: req={s['active_request']} | dispatched={s['dispatched_count']} | {s['message']}")


if __name__ == "__main__":
    run_demo()
