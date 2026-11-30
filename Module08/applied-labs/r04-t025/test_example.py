"""
Unit tests for Module08 Applied Lab R04-T025:
Capability Negotiation - Offline Service Adapter

Checks:
- Contract requirement: Client {'tools', 'resources'}, Server {'tools', 'prompts'} negotiates {'tools'}.
- Rejection before dispatch: Calling 'resources' is rejected before adapter dispatch.
- Dispatch of negotiated: Calling 'tools' executes on the offline adapter.
- Interface conformance: Adapter strictly satisfies CapabilityServiceAdapter protocol.
- Real-service limitations: Explicitly verifies documented boundaries of the offline mock.
- Boundary conditions: Empty and disjoint capability sets.
- Fault detection: Verifies that bypassing pre-dispatch gating leaks to adapter and fails check.
"""

import os
import sys
import unittest

# Ensure lab directory is in sys.path for unittest discovery and standalone runs
_lab_dir = os.path.dirname(os.path.abspath(__file__))
if _lab_dir not in sys.path:
    sys.path.insert(0, _lab_dir)

from example import (
    CANONICAL_CLIENT_CAPABILITIES,
    CANONICAL_SERVER_CAPABILITIES,
    CapabilityServiceAdapter,
    NegotiatedCapabilityClient,
    OfflineCapabilityServiceAdapter,
    run_canonical_scenario,
)


class TestOfflineServiceAdapterNegotiation(unittest.TestCase):
    """Test suite for offline service adapter capability negotiation and pre-dispatch gating."""

    def test_canonical_negotiation_and_pre_dispatch_rejection(self):
        """
        Contract requirement:
        Client {tools,resources}, server {tools,prompts} negotiates {tools};
        calling resources is rejected before dispatch.
        """
        out = run_canonical_scenario()

        # Negotiated set must be exactly ['tools']
        self.assertEqual(out["negotiated"], ["tools"])

        # Calling 'resources' must be rejected before dispatch
        res_call = out["resources_result"]
        self.assertEqual(res_call["status"], "REJECTED")
        self.assertFalse(res_call["dispatched"])
        self.assertIn("resources", res_call["reason"])
        self.assertIn("not negotiated", res_call["reason"])

        # Calling 'tools' must be dispatched to adapter
        tools_call = out["tools_result"]
        self.assertEqual(tools_call["status"], "DISPATCHED")
        self.assertTrue(tools_call["dispatched"])
        self.assertIn("output", tools_call["adapter_result"])

        # The offline adapter must only have recorded 1 dispatched call ('tools')
        self.assertEqual(out["adapter_dispatched_count"], 1)
        self.assertEqual(out["adapter_dispatched_calls"][0]["capability"], "tools")
        self.assertEqual(out["client_rejection_count"], 1)

    def test_adapter_implements_protocol_interface(self):
        """
        Focus requirement:
        Put the external dependency behind a callable interface and supply the deterministic local adapter.
        """
        adapter = OfflineCapabilityServiceAdapter()
        self.assertTrue(
            isinstance(adapter, CapabilityServiceAdapter),
            "OfflineCapabilityServiceAdapter must satisfy CapabilityServiceAdapter interface"
        )
        self.assertTrue(callable(adapter.fetch_server_capabilities))
        self.assertTrue(callable(adapter.execute_capability))

    def test_mock_limitations_explicitly_identified(self):
        """
        Focus requirement:
        Identify which real-service behavior this mock does not establish.
        """
        adapter = OfflineCapabilityServiceAdapter()
        limitations = adapter.MOCK_LIMITATIONS
        self.assertGreaterEqual(len(limitations), 3)

        limitations_text = " ".join(limitations).lower()
        self.assertIn("network", limitations_text)
        self.assertIn("auth", limitations_text)
        self.assertIn("gpu", limitations_text)

    def test_boundary_empty_and_disjoint_capabilities(self):
        """Boundary test: Empty or disjoint capability negotiation."""
        # Empty server capabilities
        empty_adapter = OfflineCapabilityServiceAdapter(supported_capabilities=set())
        client_empty = NegotiatedCapabilityClient({"tools", "resources"}, empty_adapter)
        neg_empty = client_empty.negotiate()
        self.assertEqual(neg_empty, set())

        res = client_empty.dispatch("tools")
        self.assertEqual(res["status"], "REJECTED")
        self.assertEqual(len(empty_adapter.dispatched_calls), 0)

        # Disjoint capabilities
        disjoint_adapter = OfflineCapabilityServiceAdapter(supported_capabilities={"prompts", "embeddings"})
        client_disjoint = NegotiatedCapabilityClient({"tools", "resources"}, disjoint_adapter)
        neg_disjoint = client_disjoint.negotiate()
        self.assertEqual(neg_disjoint, set())

        res_disjoint = client_disjoint.dispatch("resources")
        self.assertEqual(res_disjoint["status"], "REJECTED")
        self.assertEqual(len(disjoint_adapter.dispatched_calls), 0)

    def test_boundary_full_shared_capabilities(self):
        """Boundary test: When client and server fully share capabilities."""
        shared_caps = {"tools", "resources", "prompts"}
        adapter = OfflineCapabilityServiceAdapter(supported_capabilities=shared_caps)
        client = NegotiatedCapabilityClient(shared_caps, adapter)

        negotiated = client.negotiate()
        self.assertEqual(negotiated, shared_caps)

        for cap in shared_caps:
            resp = client.dispatch(cap, {"test": True})
            self.assertEqual(resp["status"], "DISPATCHED")

        self.assertEqual(len(adapter.dispatched_calls), 3)

    def test_deliberate_faulty_client_leaks_to_adapter(self):
        """
        Verification requirement:
        Demonstrates that a faulty client that omits pre-dispatch gating
        attempts an illegal dispatch and fails assertions.
        """
        class FaultyClient:
            def __init__(self, adapter):
                self.adapter = adapter
                self.negotiated = {"tools"}  # Correctly negotiated only tools

            def faulty_dispatch(self, capability):
                # Bug: fails to check if capability in self.negotiated before dispatching
                return self.adapter.execute_capability(capability)

        adapter = OfflineCapabilityServiceAdapter({"tools", "prompts"})
        faulty = FaultyClient(adapter)

        # The adapter's defense-in-depth rejects unnegotiated 'resources'
        with self.assertRaises(ValueError) as ctx:
            faulty.faulty_dispatch("resources")

        self.assertIn("cannot execute unsupported capability", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
