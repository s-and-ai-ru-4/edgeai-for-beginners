"""Regression tests and worked example checks for R04-T057 model-manifest selection."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

from example import DEFAULT_SYNTHETIC_MANIFEST, select_models


class ModelManifestSelectionTests(unittest.TestCase):
    def setUp(self):
        self.manifest = DEFAULT_SYNTHETIC_MANIFEST

    def test_default_manifest_budget6_context1024_admits_only_a(self):
        """Verifies the core contract: budget RAM 6 and context 1024 admits only Fixture A."""
        result = select_models(
            manifest=self.manifest,
            ram_budget_gb=6.0,
            requested_context=1024,
        )

        self.assertEqual(result["total_evaluated"], 2)
        self.assertEqual(result["admitted_count"], 1)
        self.assertEqual(result["excluded_count"], 1)

        # Admitted is Fixture-A
        admitted_names = [m["name"] for m in result["admitted_models"]]
        self.assertEqual(admitted_names, ["Fixture-A"])

        # Excluded is Fixture-B with explicit RAM excess reason
        excluded_entry = result["excluded_models"][0]
        self.assertEqual(excluded_entry["name"], "Fixture-B")
        self.assertIn("Required RAM (8 GB) exceeds budget (6.0 GB)", excluded_entry["reasons"][0])

    def test_regression_exact_output_structure(self):
        """Regression test verifying stable keys and worked explanation presence."""
        result = select_models(
            manifest=self.manifest,
            ram_budget_gb=6.0,
            requested_context=1024,
        )
        self.assertIn("worked_explanation", result)
        self.assertIn("Input constraints: RAM budget = 6.0 GB", result["worked_explanation"])
        self.assertIn("Fixture-A: Admitted", result["worked_explanation"])
        self.assertIn("Fixture-B: Excluded", result["worked_explanation"])

    def test_context_rejection_boundary(self):
        """When requested context is 3000, Fixture A is excluded on context, Fixture B on RAM."""
        result = select_models(
            manifest=self.manifest,
            ram_budget_gb=6.0,
            requested_context=3000,
        )
        self.assertEqual(result["admitted_count"], 0)
        self.assertEqual(result["excluded_count"], 2)

        fixture_a_reasons = next(e["reasons"] for e in result["excluded_models"] if e["name"] == "Fixture-A")
        self.assertTrue(any("Max context window (2048) is smaller than requested context (3000)" in r for r in fixture_a_reasons))

    def test_expanded_budget_admits_both(self):
        """When budget is 16 GB and context 2048, both fixtures are admitted."""
        result = select_models(
            manifest=self.manifest,
            ram_budget_gb=16.0,
            requested_context=2048,
        )
        self.assertEqual(result["admitted_count"], 2)
        self.assertEqual(result["excluded_count"], 0)

    def test_negative_or_zero_budget_rejected(self):
        """Negative RAM budget or context must raise ValueError."""
        with self.assertRaisesRegex(ValueError, "ram_budget_gb must be positive"):
            select_models(self.manifest, -1.0, 1024)
        with self.assertRaisesRegex(ValueError, "requested_context must be positive"):
            select_models(self.manifest, 6.0, 0)

    def test_cli_execution_fresh_process(self):
        """Fresh-process CLI check ensures clean exit 0 and valid JSON."""
        script = Path(__file__).with_name("example.py")
        res = subprocess.run(
            [sys.executable, str(script), "--ram-budget", "6.0", "--context", "1024"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["admitted_count"], 1)
        self.assertEqual(data["admitted_models"][0]["name"], "Fixture-A")


if __name__ == "__main__":
    unittest.main()
