"""
Unit tests for Module02 Applied Lab R04-T027:
Model Manifest Selection — Worked Example with Checks

Checks:
- Canonical regression: exact expected values match published worked example.
- Canonical contract: RAM 6 GB / context 1024 → admits only Fixture A.
- Worked narrative: step-by-step explanation records correct outcomes per entry.
- Boundary: exact-threshold RAM and context admit / exclude as expected.
- Failure scenarios: multi-failure, all excluded, all admitted.
- Fault detection: deliberate wrong result makes the regression assert fail.
"""

import os
import sys
import unittest

_lab_dir = os.path.dirname(os.path.abspath(__file__))
if _lab_dir not in sys.path:
    sys.path.insert(0, _lab_dir)

from example import (
    CANONICAL_MANIFEST,
    CANONICAL_RAM_BUDGET_GB,
    CANONICAL_REQUESTED_CONTEXT,
    FIXTURE_A,
    FIXTURE_B,
    ModelManifestEntry,
    REGRESSION_EXPECTED,
    assert_regression,
    run_canonical_scenario,
    select_eligible,
)


class TestModelManifestSelection(unittest.TestCase):

    # ------------------------------------------------------------------
    # Regression guard
    # ------------------------------------------------------------------
    def test_canonical_regression_matches_published_expected(self):
        """The exact worked example must match the published expected values."""
        result = run_canonical_scenario()
        # Must not raise
        assert_regression(result)

    # ------------------------------------------------------------------
    # Contract
    # ------------------------------------------------------------------
    def test_canonical_admits_only_fixture_a(self):
        """RAM 6 GB / context 1024 → only Fixture A admitted."""
        result = run_canonical_scenario()
        self.assertEqual(result["eligible_ids"], ["fixture-a"])
        self.assertIn("fixture-b", result["excluded"])
        reasons_b = result["excluded"]["fixture-b"]
        self.assertTrue(
            any("RAM requirement" in r for r in reasons_b),
            "Fixture B must report a RAM failure reason",
        )

    # ------------------------------------------------------------------
    # Worked narrative
    # ------------------------------------------------------------------
    def test_worked_steps_contain_pass_fail_markers(self):
        """The narrative must include PASS/FAIL markers for each constraint."""
        result = run_canonical_scenario()
        narrative = "\n".join(result["worked_steps"])
        # Fixture A passes both
        self.assertIn("PASS RAM", narrative)
        self.assertIn("PASS CTX", narrative)
        # Fixture B fails RAM
        self.assertIn("FAIL RAM", narrative)
        # Both outcomes recorded
        self.assertIn("ADMITTED", narrative)
        self.assertIn("EXCLUDED", narrative)

    def test_worked_steps_contain_input_summary(self):
        """First narrative step must summarise the inputs."""
        result = run_canonical_scenario()
        first_step = result["worked_steps"][0]
        self.assertIn("6.0 GB", first_step)
        self.assertIn("1024 tokens", first_step)

    # ------------------------------------------------------------------
    # Boundary conditions
    # ------------------------------------------------------------------
    def test_boundary_exact_ram_admits(self):
        """Budget exactly equals Fixture A's requirement → Fixture A admitted."""
        result = select_eligible(CANONICAL_MANIFEST, 4.0, 1024)
        self.assertIn("fixture-a", result["eligible_ids"])
        self.assertNotIn("fixture-b", result["eligible_ids"])

    def test_boundary_one_below_ram_excludes_a(self):
        """Budget 1 p below Fixture A's requirement → both excluded."""
        result = select_eligible(CANONICAL_MANIFEST, 3.99, 1024)
        self.assertEqual(result["eligible_ids"], [])
        self.assertIn("fixture-a", result["excluded"])
        self.assertIn("fixture-b", result["excluded"])

    def test_boundary_exact_context_admits_a(self):
        """Requested context exactly equals Fixture A's capacity → Fixture A admitted."""
        result = select_eligible(CANONICAL_MANIFEST, 6.0, 2048)
        self.assertIn("fixture-a", result["eligible_ids"])

    def test_boundary_over_context_excludes_a(self):
        """Requesting 1 token over Fixture A's capacity → Fixture A excluded."""
        result = select_eligible(CANONICAL_MANIFEST, 6.0, 2049)
        self.assertNotIn("fixture-a", result["eligible_ids"])
        self.assertIn("fixture-a", result["excluded"])
        reasons = result["excluded"]["fixture-a"]
        self.assertTrue(any("Context capacity" in r for r in reasons))

    # ------------------------------------------------------------------
    # Failure scenarios
    # ------------------------------------------------------------------
    def test_multi_failure_both_constraints(self):
        """Entry failing both RAM and context must list two reasons."""
        heavy = [
            ModelManifestEntry(
                model_id="heavy", display_name="Heavy", min_ram_gb=16.0, max_context_tokens=512
            )
        ]
        result = select_eligible(heavy, 8.0, 2048)
        self.assertEqual(result["eligible_ids"], [])
        reasons = result["excluded"]["heavy"]
        self.assertEqual(len(reasons), 2)
        self.assertTrue(any("RAM" in r for r in reasons))
        self.assertTrue(any("Context" in r for r in reasons))

    def test_all_admitted_generous_budget(self):
        """Ample budget admits both fixtures."""
        result = select_eligible(CANONICAL_MANIFEST, 16.0, 512)
        self.assertEqual(sorted(result["eligible_ids"]), ["fixture-a", "fixture-b"])
        self.assertEqual(result["excluded"], {})

    # ------------------------------------------------------------------
    # Fault detection
    # ------------------------------------------------------------------
    def test_deliberate_wrong_result_fails_regression(self):
        """
        A tampered result that admits Fixture B must fail the regression assert.
        """
        tampered = {
            "eligible_ids": ["fixture-a", "fixture-b"],   # wrong – B should be excluded
            "excluded": {},
        }
        with self.assertRaises(AssertionError):
            assert_regression(tampered)

    def test_deliberate_missing_reason_fails_regression(self):
        """A result missing the RAM reason fragment must fail the regression."""
        bad = {
            "eligible_ids": ["fixture-a"],
            "excluded": {"fixture-b": ["some other unrelated reason"]},
        }
        with self.assertRaises(AssertionError):
            assert_regression(bad)


if __name__ == "__main__":
    unittest.main()
