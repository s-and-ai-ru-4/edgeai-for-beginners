"""Unit tests for R04-T034 model-manifest selection offline adapter."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

from example import local_synthetic_manifest_adapter, select_eligible_models


class TestModelManifestSelection(unittest.TestCase):
    """Normal, boundary, and failure tests for model-manifest selection."""

    def test_default_fixture_admits_only_a(self) -> None:
        """Budget RAM 6 and context 1024 admits only fixture A and explains B."""
        result = select_eligible_models(ram_budget_gb=6, requested_context=1024)
        self.assertEqual([m["id"] for m in result["eligible"]], ["A"])
        self.assertEqual([m["id"] for m in result["excluded"]], ["B"])
        self.assertIn("requires RAM 8 GB, exceeds budget 6 GB", result["excluded"][0]["reasons"])
        self.assertTrue(result["simulation_mode"])

    def test_boundary_exact_ram_and_context(self) -> None:
        """Exact boundary RAM 8 and context 2048 admits both; context 4096 admits only B."""
        both = select_eligible_models(ram_budget_gb=8, requested_context=2048)
        self.assertEqual([m["id"] for m in both["eligible"]], ["A", "B"])
        self.assertEqual(both["excluded"], [])

        only_b = select_eligible_models(ram_budget_gb=8, requested_context=4096)
        self.assertEqual([m["id"] for m in only_b["eligible"]], ["B"])
        self.assertEqual([m["id"] for m in only_b["excluded"]], ["A"])

    def test_context_exceeding_a_excludes_a(self) -> None:
        """Context 3000 with RAM 6 excludes both A (context) and B (RAM)."""
        result = select_eligible_models(ram_budget_gb=6, requested_context=3000)
        self.assertEqual(result["eligible"], [])
        excluded_by_id = {item["id"]: item["reasons"] for item in result["excluded"]}
        self.assertIn("max context 2048 is below requested 3000", excluded_by_id["A"][0])
        self.assertIn("requires RAM 8 GB, exceeds budget 6 GB", excluded_by_id["B"][0])

    def test_custom_callable_interface_adapter(self) -> None:
        """External dependency is injected via the callable ManifestProvider interface."""
        def custom_adapter() -> list[dict]:
            return [{"id": "C", "name": "custom-c", "min_ram_gb": 2, "max_context": 512}]

        result = select_eligible_models(
            ram_budget_gb=4,
            requested_context=512,
            manifest_provider=custom_adapter,
        )
        self.assertEqual([m["id"] for m in result["eligible"]], ["C"])
        self.assertEqual(local_synthetic_manifest_adapter()[0]["id"], "A")

    def test_invalid_inputs_raise_value_error(self) -> None:
        """Non-positive RAM budget or context length fails explicitly."""
        with self.assertRaises(ValueError):
            select_eligible_models(ram_budget_gb=0, requested_context=1024)
        with self.assertRaises(ValueError):
            select_eligible_models(ram_budget_gb=6, requested_context=0)

    def test_cli_invocation_fresh_process(self) -> None:
        """Fresh-process CLI execution exits 0 and outputs expected fixture selection."""
        script = Path(__file__).resolve().parent / "example.py"
        proc = subprocess.run(
            [sys.executable, str(script)],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn('"id": "A"', proc.stdout)
        self.assertIn('"excluded"', proc.stdout)


if __name__ == "__main__":
    unittest.main()
