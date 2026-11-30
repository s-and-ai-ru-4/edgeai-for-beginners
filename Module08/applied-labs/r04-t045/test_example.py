"""Unit and CLI regression tests for R04-T045 capability negotiation example."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any, Dict, List, Tuple

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import (  # noqa: E402
    DEFAULT_CLIENT_CAPABILITIES,
    DEFAULT_EQUIVALENCE_SCENARIOS,
    DEFAULT_SERVER_CAPABILITIES,
    CapabilityNegotiator,
    SessionDispatcher,
    invoke_session_baseline,
    invoke_session_refactored,
    verify_before_after_equivalence,
)


class CapabilityNegotiationTests(unittest.TestCase):
    def test_canonical_intersection_and_tools_dispatch(self) -> None:
        calls: List[Tuple[str, Dict[str, Any]]] = []

        def spy(capability: str, payload: Dict[str, Any]) -> Dict[str, Any]:
            calls.append((capability, dict(payload)))
            return {"ok": True, "capability": capability}

        baseline = invoke_session_baseline(
            DEFAULT_CLIENT_CAPABILITIES,
            DEFAULT_SERVER_CAPABILITIES,
            "tools",
            payload={"name": "echo", "text": "hello"},
            dispatcher=spy,
        )
        self.assertEqual(baseline["status"], "ok")
        self.assertTrue(baseline["dispatched"])
        self.assertEqual(baseline["negotiated_capabilities"], ["tools"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "tools")

    def test_unnegotiated_resources_rejected_before_dispatch(self) -> None:
        baseline_calls: List[Tuple[str, Dict[str, Any]]] = []
        refactored_calls: List[Tuple[str, Dict[str, Any]]] = []

        def baseline_spy(cap: str, data: Dict[str, Any]) -> Dict[str, Any]:
            baseline_calls.append((cap, data))
            return {"unexpected": True}

        def refactored_spy(cap: str, data: Dict[str, Any]) -> Dict[str, Any]:
            refactored_calls.append((cap, data))
            return {"unexpected": True}

        baseline = invoke_session_baseline(
            {"tools", "resources"},
            {"tools", "prompts"},
            "resources",
            payload={"uri": "local://doc.md"},
            dispatcher=baseline_spy,
        )
        refactored = invoke_session_refactored(
            {"tools", "resources"},
            {"tools", "prompts"},
            "resources",
            payload={"uri": "local://doc.md"},
            dispatcher=refactored_spy,
        )

        self.assertEqual(baseline, refactored)
        self.assertEqual(refactored["status"], "rejected")
        self.assertFalse(refactored["dispatched"])
        self.assertEqual(refactored["negotiated_capabilities"], ["tools"])
        self.assertEqual(refactored["error_code"], "CAPABILITY_NOT_NEGOTIATED")
        self.assertIsNone(refactored["result"])
        self.assertEqual(baseline_calls, [])
        self.assertEqual(refactored_calls, [])

    def test_server_only_and_unlisted_capabilities_rejected_before_dispatch(self) -> None:
        calls: List[str] = []

        def spy(cap: str, _data: Dict[str, Any]) -> Dict[str, Any]:
            calls.append(cap)
            return {}

        negotiator = CapabilityNegotiator({"tools", "resources"}, {"tools", "prompts"})
        dispatcher = SessionDispatcher(negotiator=negotiator, dispatcher=spy)

        for disallowed in ("prompts", "sampling"):
            with self.subTest(capability=disallowed):
                out = dispatcher.invoke(disallowed, {})
                self.assertEqual(out["status"], "rejected")
                self.assertFalse(out["dispatched"])
                self.assertEqual(out["error_code"], "CAPABILITY_NOT_NEGOTIATED")

        self.assertEqual(calls, [])

    def test_boundary_sets_and_invalid_capability_inputs(self) -> None:
        disjoint = invoke_session_refactored(["resources"], ["prompts"], "resources")
        self.assertEqual(disjoint["negotiated_capabilities"], [])
        self.assertFalse(disjoint["dispatched"])

        empty_client = invoke_session_refactored([], ["tools"], "tools")
        self.assertEqual(empty_client["negotiated_capabilities"], [])
        self.assertFalse(empty_client["dispatched"])

        with self.assertRaises(ValueError):
            CapabilityNegotiator(["tools", ""], ["tools"])
        with self.assertRaises(ValueError):
            CapabilityNegotiator("tools", ["tools"])  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            invoke_session_refactored(["tools"], ["tools"], "   ")

    def test_before_after_equivalence_across_all_fixtures(self) -> None:
        report = verify_before_after_equivalence(DEFAULT_EQUIVALENCE_SCENARIOS)
        self.assertTrue(report["all_equivalent"])
        self.assertEqual(report["scenario_count"], len(DEFAULT_EQUIVALENCE_SCENARIOS))
        self.assertEqual(report["passed_count"], report["scenario_count"])

    def test_equivalence_harness_detects_contract_mismatch(self) -> None:
        wrong_expectation = [
            {
                "name": "deliberate_wrong_expectation",
                "client_capabilities": ["tools", "resources"],
                "server_capabilities": ["tools", "prompts"],
                "capability": "resources",
                "payload": {},
                "expected_status": "ok",
                "expected_dispatched": True,
                "expected_negotiated": ["tools", "resources"],
            }
        ]
        report = verify_before_after_equivalence(wrong_expectation)
        self.assertFalse(report["all_equivalent"])
        self.assertEqual(report["passed_count"], 0)

    def test_cli_fresh_process_normal_failure_and_equivalence(self) -> None:
        script = str(LAB_DIR / "example.py")

        normal = subprocess.run(
            [sys.executable, script, "--call", "tools"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(normal.returncode, 0, msg=normal.stderr)
        normal_data = json.loads(normal.stdout)
        self.assertTrue(normal_data["equivalent"])
        self.assertTrue(normal_data["refactored"]["dispatched"])

        rejected = subprocess.run(
            [sys.executable, script, "--call", "resources"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(rejected.returncode, 2, msg=rejected.stderr)
        rejected_data = json.loads(rejected.stdout)
        self.assertTrue(rejected_data["equivalent"])
        self.assertFalse(rejected_data["refactored"]["dispatched"])
        self.assertEqual(rejected_data["refactored"]["error_code"], "CAPABILITY_NOT_NEGOTIATED")

        equiv = subprocess.run(
            [sys.executable, script, "--verify-equivalence"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(equiv.returncode, 0, msg=equiv.stderr)
        equiv_data = json.loads(equiv.stdout)
        self.assertTrue(equiv_data["all_equivalent"])

        invalid = subprocess.run(
            [sys.executable, script, "--call", ""],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(invalid.returncode, 1)


if __name__ == "__main__":
    unittest.main()
