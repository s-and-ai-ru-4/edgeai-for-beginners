"""Unit and scenario assessment tests for R04-T060 model manifest selection."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

from example import DEFAULT_PHI_SYNTHETIC_MANIFEST, select_phi_models


class PhiModelManifestSelectionTests(unittest.TestCase):
    def setUp(self):
        self.manifest = DEFAULT_PHI_SYNTHETIC_MANIFEST

    def test_question_1_predict_output(self):
        """Applied Question 1 check: Budget 6.0 GB RAM and 1024 context admits only Fixture-A."""
        result = select_phi_models(
            manifest=self.manifest,
            ram_budget_gb=6.0,
            requested_context=1024,
        )

        self.assertEqual(result["admitted_count"], 1)
        self.assertEqual(result["admitted_models"][0]["name"], "Fixture-A")

        self.assertEqual(result["excluded_count"], 1)
        self.assertEqual(result["excluded_models"][0]["name"], "Fixture-B")
        self.assertIn("Required RAM (8 GB) exceeds budget (6.0 GB)", result["excluded_models"][0]["reasons"][0])

    def test_question_2_diagnose_failure(self):
        """Applied Question 2 check: Requesting context 4096 under 6.0 GB RAM diagnoses independent failures."""
        result = select_phi_models(
            manifest=self.manifest,
            ram_budget_gb=6.0,
            requested_context=4096,
        )

        self.assertEqual(result["admitted_count"], 0)
        self.assertEqual(result["excluded_count"], 2)

        # Fixture-A diagnosed with context capacity failure
        fixture_a = next(m for m in result["excluded_models"] if m["name"] == "Fixture-A")
        self.assertTrue(any("Max context window (2048) is smaller than requested context (4096)" in r for r in fixture_a["reasons"]))

        # Fixture-B diagnosed with RAM excess failure
        fixture_b = next(m for m in result["excluded_models"] if m["name"] == "Fixture-B")
        self.assertTrue(any("Required RAM (8 GB) exceeds budget (6.0 GB)" in r for r in fixture_b["reasons"]))

    def test_question_3_choose_boundary_policy(self):
        """Applied Question 3 check: Inclusive equality admits model whose RAM matches budget exactly."""
        # Exact boundary: 4.0 GB budget with 4.0 GB requirement
        result = select_phi_models(
            manifest=self.manifest,
            ram_budget_gb=4.0,
            requested_context=1024,
        )

        self.assertEqual(result["admitted_count"], 1)
        self.assertEqual(result["admitted_models"][0]["name"], "Fixture-A")

    def test_negative_budget_raises_value_error(self):
        """Validates that non-positive budgets or contexts are rejected."""
        with self.assertRaisesRegex(ValueError, "ram_budget_gb must be positive"):
            select_phi_models(self.manifest, -5.0, 1024)
        with self.assertRaisesRegex(ValueError, "requested_context must be positive"):
            select_phi_models(self.manifest, 6.0, -100)

    def test_cli_execution_fresh_process(self):
        """Fresh-process CLI check verifies standard execution and --questions flag."""
        script = Path(__file__).with_name("example.py")

        # Standard execution
        p1 = subprocess.run(
            [sys.executable, str(script), "--ram-budget", "6.0", "--context", "1024"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p1.returncode, 0, p1.stderr)
        data1 = json.loads(p1.stdout)
        self.assertEqual(data1["admitted_count"], 1)
        self.assertEqual(data1["admitted_models"][0]["name"], "Fixture-A")

        # --questions flag
        p2 = subprocess.run(
            [sys.executable, str(script), "--questions"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p2.returncode, 0, p2.stderr)
        data2 = json.loads(p2.stdout)
        self.assertEqual(len(data2), 3)


if __name__ == "__main__":
    unittest.main()
