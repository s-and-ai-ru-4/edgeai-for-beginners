#!/usr/bin/env python3
"""
Module08 Applied Lab R04-T025: Capability Negotiation - Offline Service Adapter

Contract:
- Client capabilities: {'tools', 'resources'}
- Server capabilities: {'tools', 'prompts'}
- Negotiated capabilities: Client intersect Server -> {'tools'}
- Invocation of 'resources' is rejected before dispatch to the adapter.
- Invocation of 'tools' passes pre-dispatch gating and executes via the adapter.

Focus:
- Abstract the external dependency behind a clean callable interface (Protocol/Interface).
- Supply a deterministic local adapter for offline testing and bounded execution.
- Explicitly identify and document which real-service behaviors this mock does NOT establish.

Scope & Real-Service Limitations:
- Real-service behaviors NOT established:
  1. Network transport (HTTP/gRPC latency, socket drops, packet timeouts, retries).
  2. Live authentication (API token renewal, OAuth2 scopes, Azure RBAC roles).
  3. Dynamic server capability renegotiation or runtime deprecation.
  4. Real model inference (token generation, streaming WebSockets, GPU memory contention).
"""

from typing import Any, Dict, List, Optional, Protocol, Set, runtime_checkable


@runtime_checkable
class CapabilityServiceAdapter(Protocol):
    """
    Callable interface abstracting external service dependencies
    (e.g., Azure AI Foundry / OpenAI SDK backends).
    """

    def fetch_server_capabilities(self) -> Set[str]:
        """Queries and returns capabilities supported by the remote service."""
        ...

    def execute_capability(self, capability: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Dispatches and executes an operation on the remote service."""
        ...


class OfflineCapabilityServiceAdapter:
    """
    Deterministic local adapter simulating remote service capability discovery
    and execution without network, cloud, or physical GPU dependencies.
    """

    MOCK_LIMITATIONS: List[str] = [
        "Network transport dynamics (zero latency, no socket timeouts or dropped packets)",
        "Authentication & authorization (no token validation, RBAC, or expired credential checks)",
        "Dynamic capability mutation (server capabilities are static fixtures)",
        "Actual LLM generation (no GPU compute, KV-cache allocation, or token streaming)",
    ]

    def __init__(self, supported_capabilities: Optional[Set[str]] = None):
        self._capabilities: Set[str] = (
            set(supported_capabilities) if supported_capabilities is not None else {"tools", "prompts"}
        )
        self.dispatched_calls: List[Dict[str, Any]] = []

    def fetch_server_capabilities(self) -> Set[str]:
        """Returns the configured server capabilities deterministically."""
        return set(self._capabilities)

    def execute_capability(self, capability: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Executes the capability handler locally.
        Defense in depth: rejects if capability is not supported on this server.
        """
        payload = payload or {}
        if capability not in self._capabilities:
            raise ValueError(f"Adapter backend cannot execute unsupported capability: '{capability}'")

        call_record = {
            "call_id": len(self.dispatched_calls) + 1,
            "capability": capability,
            "payload": payload,
        }
        self.dispatched_calls.append(call_record)

        return {
            "execution_id": f"exec-offline-{len(self.dispatched_calls)}",
            "capability": capability,
            "output": f"Deterministic local mock output for '{capability}'",
            "payload_echo": payload,
        }


class NegotiatedCapabilityClient:
    """
    Client orchestrator that negotiates capabilities with an injected service adapter
    and enforces pre-dispatch gating to reject unnegotiated capabilities.
    """

    def __init__(
        self,
        client_capabilities: Set[str],
        adapter: CapabilityServiceAdapter,
    ):
        self.client_capabilities: Set[str] = set(client_capabilities)
        self.adapter: CapabilityServiceAdapter = adapter
        self.negotiated_capabilities: Optional[Set[str]] = None
        self.rejection_log: List[Dict[str, Any]] = []

    def negotiate(self) -> Set[str]:
        """
        Discovers remote capabilities via the adapter and computes the mutual intersection.
        """
        server_caps = self.adapter.fetch_server_capabilities()
        self.negotiated_capabilities = self.client_capabilities.intersection(server_caps)
        return set(self.negotiated_capabilities)

    def dispatch(self, capability: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Dispatches a capability request.
        Pre-dispatch gate: if capability was not negotiated, rejects BEFORE dispatch.
        """
        if self.negotiated_capabilities is None:
            raise RuntimeError("Capabilities must be negotiated before dispatching.")

        payload = payload or {}

        # Pre-dispatch check
        if capability not in self.negotiated_capabilities:
            reason = (
                f"Capability '{capability}' was not negotiated. "
                f"Mutually agreed capabilities: {sorted(list(self.negotiated_capabilities))}"
            )
            rejection_entry = {
                "capability": capability,
                "reason": reason,
                "payload": payload,
            }
            self.rejection_log.append(rejection_entry)
            return {
                "status": "REJECTED",
                "capability": capability,
                "reason": reason,
                "dispatched": False,
            }

        # Passed gating -> delegate to service adapter
        result = self.adapter.execute_capability(capability, payload)
        return {
            "status": "DISPATCHED",
            "capability": capability,
            "adapter_result": result,
            "dispatched": True,
        }


# Canonical educational fixtures for R04-T025
CANONICAL_CLIENT_CAPABILITIES: Set[str] = {"tools", "resources"}
CANONICAL_SERVER_CAPABILITIES: Set[str] = {"tools", "prompts"}


def run_canonical_scenario() -> Dict[str, Any]:
    """
    Executes the canonical R04-T025 contract:
    - Client: {'tools', 'resources'}
    - Server Adapter: {'tools', 'prompts'}
    - Negotiated: {'tools'}
    - Invoking 'resources': Rejected before dispatch (adapter not called)
    - Invoking 'tools': Dispatched to adapter
    """
    adapter = OfflineCapabilityServiceAdapter(CANONICAL_SERVER_CAPABILITIES)
    client = NegotiatedCapabilityClient(CANONICAL_CLIENT_CAPABILITIES, adapter)

    negotiated = client.negotiate()
    res_resources = client.dispatch("resources", {"target": "resource://data"})
    res_tools = client.dispatch("tools", {"tool_name": "calculator", "args": [2, 2]})

    return {
        "negotiated": sorted(list(negotiated)),
        "resources_result": res_resources,
        "tools_result": res_tools,
        "adapter_dispatched_count": len(adapter.dispatched_calls),
        "adapter_dispatched_calls": adapter.dispatched_calls,
        "client_rejection_count": len(client.rejection_log),
        "mock_limitations": OfflineCapabilityServiceAdapter.MOCK_LIMITATIONS,
    }


def run_demo() -> None:
    """CLI demonstration of the offline service adapter pattern."""
    print("======================================================================")
    print("R04-T025: Capability Negotiation - Offline Service Adapter Demo")
    print("Teaching Mock: Deterministic local adapter for Chainlit / Foundry patterns.")
    print("======================================================================")
    print(f"Client Capabilities: {sorted(list(CANONICAL_CLIENT_CAPABILITIES))}")
    print(f"Server Capabilities: {sorted(list(CANONICAL_SERVER_CAPABILITIES))}\n")

    out = run_canonical_scenario()

    print(f"[*] Negotiated Capabilities: {out['negotiated']}")
    print(f"[*] Invoking 'resources': {out['resources_result']['status']}")
    print(f"    Reason: {out['resources_result']['reason']}")
    print(f"[*] Invoking 'tools': {out['tools_result']['status']}")
    print(f"    Adapter Output: {out['tools_result']['adapter_result']['output']}")
    print(f"\n[*] Total Calls Reached Adapter: {out['adapter_dispatched_count']} (Only 'tools', never 'resources')")

    print("\n--- Identified Real-Service Behaviors NOT Established by Mock ---")
    for i, lim in enumerate(out["mock_limitations"], 1):
        print(f" {i}. {lim}")


if __name__ == "__main__":
    run_demo()
