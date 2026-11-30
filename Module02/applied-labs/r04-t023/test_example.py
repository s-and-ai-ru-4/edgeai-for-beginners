"""
Unit tests for Module02 Applied Lab R04-T023:
Model Manifest Selection - Comparing Two Approaches

Checks:
- Normal scenario: RAM budget 6 GB, requested context 1024 tokens admits only Fixture A.
- Boundary conditions: Exact thresholds for RAM (4 GB) and context (2048 tokens).
- Failure reporting: Verifies explicit reasons when entries exceed RAM or lack context.
- Dual-approach consensus: Compares direct implementation with independent decision table.
- Fault detection: Verifies that deliberate faulty selection logic fails verification.
"""

import os
import sys
import unittest

# Ensure lab directory is in sys.path for unittest discovery and standalone runs
_lab_dir = os.path.dirname(os.path.abspath(__file__))
if _lab_dir not in sys.path:
    sys.path.insert(0, _lab_dir)

from example import (
    CANONICAL_FIXTURES,
    ModelManifestEntry,
    compare_selection_approaches,
    select_eligible_direct,
    select_eligible_independent_table,
)


class TestModelManifestSelection(unittest.TestCase):
    """Test suite for synthetic model manifest selection and approach comparison."""

    def test_canonical_scenario_admits_only_fixture_a(self):
        """
        Contract requirement:
        Fixture A needs RAM4/context2048, B RAM8/context4096;
        budget RAM6 and requested context1024 admits only A.
        """
        ram_budget = 6.0
        requested_context = 1024

        direct_res = select_eligible_direct(CANONICAL_FIXTURES, ram_budget, requested_context)
        table_res = select_eligible_independent_table(CANONICAL_FIXTURES, ram_budget, requested_context)

        # Direct approach assertions
        self.assertEqual(direct_res["eligible_ids"], ["fixture-a"])
        self.assertIn("fixture-b", direct_res["excluded"])
        self.assertTrue(
            any("RAM requirement" in msg for msg in direct_res["excluded"]["fixture-b"]),
            "Fixture B must report RAM failure reason"
        )

        # Independent table approach assertions
        self.assertEqual(table_res["eligible_ids"], ["fixture-a"])
        self.assertIn("fixture-b", table_res["excluded"])
        self.assertFalse(table_res["decision_matrix"]["fixture-b"]["ram_satisfied"])
        self.assertTrue(table_res["decision_matrix"]["fixture-b"]["context_satisfied"])

        # Consensus check
        comparison = compare_selection_approaches(CANONICAL_FIXTURES, ram_budget, requested_context)
        self.assertTrue(comparison["consensus"])
        self.assertEqual(comparison["eligible_ids"], ["fixture-a"])
        self.assertEqual(comparison["excluded_ids"], ["fixture-b"])

    def test_boundary_exact_ram_threshold(self):
        """Boundary test: RAM budget exactly equals Fixture A's requirement (4.0 GB)."""
        ram_budget = 4.0
        requested_context = 1024

        res = select_eligible_direct(CANONICAL_FIXTURES, ram_budget, requested_context)
        self.assertEqual(res["eligible_ids"], ["fixture-a"])

        # Slightly below boundary excludes both
        sub_budget = 3.99
        res_sub = select_eligible_direct(CANONICAL_FIXTURES, sub_budget, requested_context)
        self.assertEqual(res_sub["eligible_ids"], [])
        self.assertIn("fixture-a", res_sub["excluded"])
        self.assertIn("fixture-b", res_sub["excluded"])

    def test_boundary_exact_context_threshold(self):
        """Boundary test: Requested context exactly equals Fixture A's capacity (2048 tokens)."""
        ram_budget = 6.0
        requested_context = 2048

        res = select_eligible_direct(CANONICAL_FIXTURES, ram_budget, requested_context)
        self.assertEqual(res["eligible_ids"], ["fixture-a"])

        # 1 token over context capacity excludes Fixture A
        over_context = 2049
        res_over = select_eligible_direct(CANONICAL_FIXTURES, ram_budget, over_context)
        self.assertEqual(res_over["eligible_ids"], [])
        self.assertIn("fixture-a", res_over["excluded"])
        self.assertTrue(
            any("Context capacity" in msg for msg in res_over["excluded"]["fixture-a"])
        )

    def test_multiple_failure_reasons(self):
        """Failure scenario: Model failing both RAM budget and context requirement."""
        custom_manifest = [
            ModelManifestEntry(
                model_id="heavy-short-model",
                display_name="Heavy Short Model",
                min_ram_gb=16.0,
                max_context_tokens=512,
            )
        ]
        ram_budget = 8.0
        requested_context = 2048

        res = select_eligible_direct(custom_manifest, ram_budget, requested_context)
        self.assertEqual(res["eligible_ids"], [])
        reasons = res["excluded"]["heavy-short-model"]
        self.assertEqual(len(reasons), 2)
        self.assertTrue(any("RAM" in r for r in reasons))
        self.assertTrue(any("Context" in r for r in reasons))

    def test_both_models_admitted_under_ample_budget(self):
        """Scenario where both fixtures meet generous resource allowances."""
        ram_budget = 16.0
        requested_context = 1024

        comparison = compare_selection_approaches(CANONICAL_FIXTURES, ram_budget, requested_context)
        self.assertTrue(comparison["consensus"])
        self.assertEqual(sorted(comparison["eligible_ids"]), ["fixture-a", "fixture-b"])
        self.assertEqual(comparison["excluded_ids"], [])

    def test_deliberate_faulty_selector_detection(self):
        """
        Verification requirement:
        Demonstrates that a deliberately faulty selector (e.g. inverted logic or missing check)
        fails validation against the independent decision table / reference truth.
        """
        def faulty_selector(manifest, ram_budget, requested_context):
            # Deliberate bug: ignores RAM constraint completely
            return [m.model_id for m in manifest if m.max_context_tokens >= requested_context]

        ram_budget = 6.0
        requested_context = 1024

        # The faulty selector would incorrectly admit fixture-b
        faulty_result = faulty_selector(CANONICAL_FIXTURES, ram_budget, requested_context)
        reference_result = select_eligible_independent_table(
            CANONICAL_FIXTURES, ram_budget, requested_context
        )["eligible_ids"]

        # Assert that the discrepancy is detected
        self.assertNotEqual(
            faulty_result,
            reference_result,
            "Faulty selector must not match the reference independent decision table"
        )
        self.assertEqual(faulty_result, ["fixture-a", "fixture-b"])
        self.assertEqual(reference_result, ["fixture-a"])


if __name__ == "__main__":
    unittest.main()
