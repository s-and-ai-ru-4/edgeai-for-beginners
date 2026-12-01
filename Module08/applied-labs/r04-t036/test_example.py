"""Unit tests for R04-T036 model-manifest selection failure and recovery."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

from example import (
    ManifestRequestError,
    evaluate_requests_with_recovery,
    select_eligible_models,
)


class TestManifestFailureAndRecovery(unittest.TestCase):
    """Normal, boundary, invalid/missing-data, and recovery tests."""

    def test_default_fixture_admits_only_a(self) -> None:
        """Budget RAM 6 and context 1024 admits only A and explains B's exclusion."""
        result = select_eligible_models(ram_budget_gb=6, requested_context=1024)
        self.assertEqual([m["id"] for m in result["eligible"]], ["A"])
        self.assertEqual([m["id"] for m in result["excluded"]], ["B"])
        self.assertIn("requires RAM 8 GB, exceeds budget 6 GB", result["excluded"][0]["reasons"])

    def test_boundary_ram_and_context(self) -> None:
        """Boundary RAM 8 / context 2048 admits both; context 4096 admits only B."""
        both = select_eligible_models(ram_budget_gb=8, requested_context=2048)
        self.assertEqual([m["id"] for m in both["eligible"]], ["A", "B"])

        only_b = select_eligible_models(ram_budget_gb=8, requested_context=4096)
        self.assertEqual([m["id"] for m in only_b["eligible"]], ["B"])
        self.assertEqual([m["id"] for m in only_b["excluded"]], ["A"])

    def test_missing_data_entry_is_explained_and_skipped(self) -> None:
        """Manifest entry missing min_ram_gb is reported in invalid_entries without crashing."""
        manifest = [
            {"id": "BROKEN", "name": "missing-ram", "max_context": 2048},
            {"id": "A", "name": "synthetic-open-model-a", "min_ram_gb": 4, "max_context": 2048},
        ]
        result = select_eligible_models(ram_budget_gb=6, requested_context=1024, manifest=manifest)
        self.assertEqual([m["id"] for m in result["eligible"]], ["A"])
        self.assertEqual(len(result["invalid_entries"]), 1)
        self.assertIn("missing required field 'min_ram_gb'", result["invalid_entries"][0]["error"])

    def test_invalid_request_raises_and_sequence_recovers_on_next_valid(self) -> None:
        """Invalid request raises ManifestRequestError; batch runner recovers on next input."""
        with self.assertRaises(ManifestRequestError):
            select_eligible_models(ram_budget_gb=0, requested_context=1024)

        outcomes = evaluate_requests_with_recovery(
            [
                {"ram_budget_gb": -2, "requested_context": 1024},
                {"ram_budget_gb": 6, "requested_context": 1024},
            ]
        )
        self.assertEqual(outcomes[0]["status"], "error")
        self.assertIn("Invalid ram_budget_gb=-2", outcomes[0]["error"])
        self.assertEqual(outcomes[1]["status"], "ok")
        self.assertEqual([m["id"] for m in outcomes[1]["result"]["eligible"]], ["A"])

    def test_cli_invocation_fresh_process(self) -> None:
        """Fresh-process CLI execution demonstrates failure then recovery."""
        script = Path(__file__).resolve().parent / "example.py"
        proc = subprocess.run(
            [sys.executable, str(script)],
            capture_output=True,
            text=True,
            check=True,
        )
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["sequence_outcomes"][0]["status"], "error")
        self.assertEqual(payload["sequence_outcomes"][1]["status"], "ok")
        self.assertEqual(
            [m["id"] for m in payload["sequence_outcomes"][1]["result"]["eligible"]],
            ["A"],
        )


if __name__ == "__main__":
    unittest.main()
