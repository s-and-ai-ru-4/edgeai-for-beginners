"""Unit tests for R04-T038 bounded conversation memory and experiment."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

from example import BoundedConversationMemory, run_controlled_experiment


class TestBoundedConversationMemory(unittest.TestCase):
    """Normal, boundary, failure, and controlled-experiment tests."""

    def test_abcd_retains_bcd_and_isolates_caller_mutation(self) -> None:
        """Adding A, B, C, D retains B, C, D; mutating returned list leaves memory intact."""
        mem = BoundedConversationMemory(max_records=3)
        for item in ("A", "B", "C", "D"):
            mem.add(item)

        returned = mem.records()
        self.assertEqual(returned, ["B", "C", "D"])
        returned.append("X")
        returned.pop(0)
        self.assertEqual(mem.records(), ["B", "C", "D"])

    def test_boundary_capacity_one_and_empty(self) -> None:
        """Empty memory returns []; capacity 1 retains only the latest record."""
        mem = BoundedConversationMemory(max_records=1)
        self.assertEqual(mem.records(), [])
        mem.add("A")
        mem.add("B")
        self.assertEqual(mem.records(), ["B"])

    def test_invalid_capacity_or_record_raises_value_error(self) -> None:
        """Non-positive capacity or empty record raises ValueError."""
        with self.assertRaises(ValueError):
            BoundedConversationMemory(max_records=0)
        mem = BoundedConversationMemory(max_records=3)
        with self.assertRaises(ValueError):
            mem.add("")

    def test_controlled_experiment_compares_three_configurations(self) -> None:
        """Controlled experiment compares 3 capacities with retention metrics."""
        comparison = run_controlled_experiment()
        self.assertEqual([row["max_records"] for row in comparison], [2, 3, 5])
        self.assertEqual([row["retained_count"] for row in comparison], [2, 3, 5])
        self.assertEqual([row["evicted_count"] for row in comparison], [8, 7, 5])
        self.assertTrue(all(row["copy_isolation_verified"] for row in comparison))

    def test_cli_invocation_fresh_process(self) -> None:
        """Fresh-process CLI execution prints contract fixture and 3-config comparison."""
        script = Path(__file__).resolve().parent / "example.py"
        proc = subprocess.run(
            [sys.executable, str(script)],
            capture_output=True,
            text=True,
            check=True,
        )
        payload = json.loads(proc.stdout)
        self.assertEqual(
            payload["contract_fixture"]["retained_after_caller_mutation"],
            ["B", "C", "D"],
        )
        self.assertEqual(len(payload["experiment_comparison"]), 3)


if __name__ == "__main__":
    unittest.main()
