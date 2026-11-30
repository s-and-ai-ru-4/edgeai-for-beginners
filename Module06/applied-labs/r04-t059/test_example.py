"""Unit tests and controlled evaluation experiment checks for R04-T059 capability negotiation."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

from example import (
    dispatch_invocation,
    negotiate_capabilities,
    run_controlled_experiment,
)


class CapabilityNegotiationTests(unittest.TestCase):
    def setUp(self):
        self.client_caps = {"tools", "resources"}
        self.server_caps = {"tools", "prompts"}

    def test_canonical_negotiation_admits_tools_rejects_resources(self):
        """Verifies core contract: client {tools, resources} + server {tools, prompts} -> negotiates {tools}."""
        negotiated = negotiate_capabilities(self.client_caps, self.server_caps)
        self.assertEqual(negotiated, {"tools"})

        # Calling 'tools' is accepted and dispatched
        res_tools = dispatch_invocation("tools", negotiated)
        self.assertTrue(res_tools["dispatched"])
        self.assertEqual(res_tools["status"], "dispatched")

        # Calling 'resources' is rejected before dispatch
        res_res = dispatch_invocation("resources", negotiated)
        self.assertFalse(res_res["dispatched"])
        self.assertEqual(res_res["status"], "rejected")
        self.assertIn("Capability 'resources' was not negotiated", res_res["error"])

    def test_reject_prompts_before_dispatch(self):
        """Server-only capability ('prompts') is also rejected because client did not advertise it."""
        negotiated = negotiate_capabilities(self.client_caps, self.server_caps)
        res_prompts = dispatch_invocation("prompts", negotiated)
        self.assertFalse(res_prompts["dispatched"])
        self.assertEqual(res_prompts["status"], "rejected")

    def test_empty_intersection_rejects_everything(self):
        """Disjoint capability sets result in empty negotiation and full rejection."""
        negotiated = negotiate_capabilities({"alpha"}, {"beta"})
        self.assertEqual(len(negotiated), 0)
        res = dispatch_invocation("alpha", negotiated)
        self.assertFalse(res["dispatched"])

    def test_controlled_experiment_correctness_and_tradeoffs(self):
        """Validates the 3-configuration evaluation experiment."""
        exp = run_controlled_experiment()
        self.assertEqual(exp["configurations_evaluated"], 3)
        results = exp["results"]

        # Config 1: Minimal homogeneous
        self.assertEqual(results[0]["negotiated_capabilities"], ["tools"])
        self.assertEqual(results[0]["gating_accuracy_pct"], 100.0)

        # Config 2: Canonical heterogeneous
        self.assertEqual(results[1]["negotiated_capabilities"], ["tools"])
        self.assertEqual(results[1]["dispatched_count"], 1)
        self.assertEqual(results[1]["rejected_count"], 2)
        self.assertEqual(results[1]["gating_accuracy_pct"], 100.0)

        # Config 3: Extended multi-capability
        self.assertEqual(results[2]["negotiated_capabilities"], ["prompts", "resources", "tools"])
        self.assertEqual(results[2]["dispatched_count"], 3)
        self.assertEqual(results[2]["rejected_count"], 3)
        self.assertEqual(results[2]["gating_accuracy_pct"], 100.0)

    def test_cli_execution_fresh_process(self):
        """Fresh-process CLI check verifies exit 0 on negotiated call and exit 2 on unnegotiated call."""
        script = Path(__file__).with_name("example.py")

        # Negotiated call ('tools') -> exit 0
        p_ok = subprocess.run(
            [sys.executable, str(script), "--client-caps", "tools", "resources", "--server-caps", "tools", "prompts", "--call", "tools"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_ok.returncode, 0, p_ok.stderr)
        data_ok = json.loads(p_ok.stdout)
        self.assertTrue(data_ok["invocation_attempt"]["dispatched"])

        # Unnegotiated call ('resources') -> exit 2
        p_fail = subprocess.run(
            [sys.executable, str(script), "--client-caps", "tools", "resources", "--server-caps", "tools", "prompts", "--call", "resources"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_fail.returncode, 2)
        data_fail = json.loads(p_fail.stdout)
        self.assertFalse(data_fail["invocation_attempt"]["dispatched"])

        # Experiment flag -> exit 0
        p_exp = subprocess.run(
            [sys.executable, str(script), "--experiment"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_exp.returncode, 0, p_exp.stderr)


if __name__ == "__main__":
    unittest.main()
