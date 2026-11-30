"""
Unit tests for Module08 Applied Lab R04-T024:
Capability Negotiation - Invariant and State Trace

Checks:
- Canonical contract: Client {'tools', 'resources'}, Server {'tools', 'prompts'} negotiates {'tools'}.
- Rejection before dispatch: Invoking 'resources' is rejected before reaching handler.
- Dispatch of negotiated: Invoking 'tools' succeeds and records execution.
- State trace tracking: Verifies intermediate state recorded after each step.
- Invariant verification: Proves invariants link intermediate states to final outputs.
- Boundary conditions: Empty sets, disjoint sets, and full intersections.
- Fault detection: Verifies that bypassing pre-dispatch gating triggers invariant failure.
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
    CapabilityNegotiationSession,
    SessionPhase,
    run_canonical_scenario,
)


class TestCapabilityNegotiation(unittest.TestCase):
    """Test suite for capability negotiation, intermediate state tracing, and invariants."""

    def test_canonical_contract_negotiation_and_rejection(self):
        """
        Contract requirement:
        Client {tools,resources}, server {tools,prompts} negotiates {tools};
        calling resources is rejected before dispatch.
        """
        result = run_canonical_scenario()

        # Negotiated set must be exactly {'tools'}
        self.assertEqual(result["negotiated"], ["tools"])

        # Calling 'resources' must be rejected before dispatch
        res_invoke = result["resources_invocation"]
        self.assertEqual(res_invoke["status"], "REJECTED")
        self.assertFalse(res_invoke["dispatched"])
        self.assertIn("not negotiated", res_invoke["reason"])
        self.assertIn("resources", res_invoke["reason"])

        # Calling 'tools' must be dispatched
        tools_invoke = result["tools_invocation"]
        self.assertEqual(tools_invoke["status"], "DISPATCHED")
        self.assertTrue(tools_invoke["dispatched"])

        # Server dispatched list must only contain 'tools'
        self.assertEqual(len(result["dispatched_calls"]), 1)
        self.assertEqual(result["dispatched_calls"][0]["capability"], "tools")

    def test_intermediate_state_trace_recorded_at_each_step(self):
        """
        Focus requirement:
        Record the intermediate state after each step and verify transition continuity.
        """
        session = CapabilityNegotiationSession(
            client_capabilities=CANONICAL_CLIENT_CAPABILITIES,
            server_capabilities=CANONICAL_SERVER_CAPABILITIES,
        )

        # Step 1: Initialized
        self.assertEqual(len(session.state_trace), 1)
        s1 = session.state_trace[0]
        self.assertEqual(s1.step, 1)
        self.assertEqual(s1.phase, SessionPhase.INITIALIZED)
        self.assertIsNone(s1.negotiated_capabilities)
        self.assertEqual(s1.dispatched_count, 0)

        # Step 2: Negotiated
        session.negotiate()
        self.assertEqual(len(session.state_trace), 2)
        s2 = session.state_trace[1]
        self.assertEqual(s2.step, 2)
        self.assertEqual(s2.phase, SessionPhase.NEGOTIATED)
        self.assertEqual(s2.negotiated_capabilities, {"tools"})

        # Step 3: Rejected unnegotiated capability
        session.dispatch("resources")
        self.assertEqual(len(session.state_trace), 3)
        s3 = session.state_trace[2]
        self.assertEqual(s3.step, 3)
        self.assertEqual(s3.phase, SessionPhase.REJECTED)
        self.assertEqual(s3.active_request, "resources")
        self.assertEqual(s3.dispatched_count, 0)

        # Step 4 & 5: Pre-dispatch validated and Dispatched
        session.dispatch("tools")
        self.assertEqual(len(session.state_trace), 5)
        s4 = session.state_trace[3]
        s5 = session.state_trace[4]
        self.assertEqual(s4.step, 4)
        self.assertEqual(s4.phase, SessionPhase.PRE_DISPATCH_VALIDATED)
        self.assertEqual(s5.step, 5)
        self.assertEqual(s5.phase, SessionPhase.DISPATCHED)
        self.assertEqual(s5.active_request, "tools")
        self.assertEqual(s5.dispatched_count, 1)

    def test_invariant_linking_intermediate_state_to_final_output(self):
        """
        Focus requirement:
        Test the invariant linking intermediate states to the final output.
        """
        session = CapabilityNegotiationSession(
            client_capabilities=CANONICAL_CLIENT_CAPABILITIES,
            server_capabilities=CANONICAL_SERVER_CAPABILITIES,
        )
        session.negotiate()
        session.dispatch("resources")
        session.dispatch("tools")

        valid, violations = session.verify_invariants()
        self.assertTrue(valid, f"Invariants failed: {violations}")
        self.assertEqual(len(violations), 0)

        # Confirm all dispatched calls link strictly to negotiated capabilities in intermediate state
        negotiated_state = session.state_trace[1].negotiated_capabilities
        for call in session.dispatched_calls:
            self.assertIn(call["capability"], negotiated_state)

    def test_boundary_empty_and_disjoint_capabilities(self):
        """Boundary test: Empty client or disjoint capabilities produce empty negotiated set."""
        # Empty client set
        empty_session = CapabilityNegotiationSession(set(), {"tools"})
        empty_neg = empty_session.negotiate()
        self.assertEqual(empty_neg, set())
        res = empty_session.dispatch("tools")
        self.assertEqual(res["status"], "REJECTED")

        # Disjoint capability sets
        disjoint_session = CapabilityNegotiationSession({"tools"}, {"prompts"})
        disjoint_neg = disjoint_session.negotiate()
        self.assertEqual(disjoint_neg, set())
        self.assertFalse(disjoint_session.dispatch("tools")["dispatched"])

    def test_boundary_identical_capability_sets(self):
        """Boundary test: Identical client and server capability sets."""
        shared = {"tools", "prompts", "embeddings"}
        session = CapabilityNegotiationSession(shared, shared)
        negotiated = session.negotiate()
        self.assertEqual(negotiated, shared)

        for cap in shared:
            res = session.dispatch(cap)
            self.assertTrue(res["dispatched"])

        valid, violations = session.verify_invariants()
        self.assertTrue(valid)
        self.assertEqual(len(session.dispatched_calls), 3)

    def test_deliberate_wrong_result_fails_invariant(self):
        """
        Verification requirement:
        A deliberate fault (bypassing pre-dispatch check to invoke unnegotiated 'resources')
        must fail invariant verification.
        """
        session = CapabilityNegotiationSession(
            client_capabilities=CANONICAL_CLIENT_CAPABILITIES,
            server_capabilities=CANONICAL_SERVER_CAPABILITIES,
        )
        session.negotiate()

        # Deliberate fault: forcefully insert unnegotiated 'resources' into dispatched calls
        session.dispatched_calls.append({
            "call_id": 999,
            "capability": "resources",
            "payload": {},
            "result": "ILLEGAL_DISPATCH_BYPASSING_CHECK",
        })

        valid, violations = session.verify_invariants()
        self.assertFalse(valid, "Invariant verification must detect illegal unnegotiated dispatch")
        self.assertTrue(
            any("Pre-Dispatch Safety Invariant Violated" in v for v in violations),
            "Violation must cite Pre-Dispatch Safety Invariant"
        )


if __name__ == "__main__":
    unittest.main()
