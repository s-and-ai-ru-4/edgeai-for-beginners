"""Unit and regression tests for R04-T037 optimization-stage ordering."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

from example import validate_optimization_plan, worked_example_plan


class TestOptimizationStageOrdering(unittest.TestCase):
    """Normal, boundary, failure, and worked-example regression tests."""

    def test_worked_example_regression(self) -> None:
        """Exact worked example [export, quantize, benchmark] is accepted with provenance."""
        stages, initial = worked_example_plan()
        result = validate_optimization_plan(stages, initial_artifacts=initial)
        self.assertTrue(result["accepted"])
        self.assertEqual(result["stage_order"], ["export", "quantize", "benchmark"])
        self.assertEqual(len(result["provenance"]), 3)
        self.assertEqual(result["provenance"][-1]["output_artifact"], "bench-report-v1")
        self.assertTrue(result["simulation_mode"])

    def test_benchmark_before_quantize_rejected(self) -> None:
        """Placing benchmark before quantize is rejected with INVALID_STAGE_ORDER."""
        stages = [
            {
                "stage": "export",
                "input_artifact": "raw-model-v1",
                "output_artifact": "onnx-fp32-v1",
            },
            {
                "stage": "benchmark",
                "input_artifact": "onnx-fp32-v1",
                "output_artifact": "bench-report-v1",
            },
            {
                "stage": "quantize",
                "input_artifact": "onnx-fp32-v1",
                "output_artifact": "onnx-int8-v1",
            },
        ]
        result = validate_optimization_plan(stages, initial_artifacts=["raw-model-v1"])
        self.assertFalse(result["accepted"])
        self.assertEqual(result["error_code"], "INVALID_STAGE_ORDER")

    def test_unknown_artifact_reference_rejected(self) -> None:
        """Referencing an unknown input_artifact is rejected with UNKNOWN_ARTIFACT."""
        stages = [
            {
                "stage": "export",
                "input_artifact": "missing-model",
                "output_artifact": "onnx-fp32-v1",
            },
            {
                "stage": "quantize",
                "input_artifact": "onnx-fp32-v1",
                "output_artifact": "onnx-int8-v1",
            },
            {
                "stage": "benchmark",
                "input_artifact": "onnx-int8-v1",
                "output_artifact": "bench-report-v1",
            },
        ]
        result = validate_optimization_plan(stages, initial_artifacts=["raw-model-v1"])
        self.assertFalse(result["accepted"])
        self.assertEqual(result["error_code"], "UNKNOWN_ARTIFACT")

    def test_empty_plan_rejected(self) -> None:
        """Boundary empty plan is rejected with EMPTY_PLAN."""
        result = validate_optimization_plan([], initial_artifacts=["raw-model-v1"])
        self.assertFalse(result["accepted"])
        self.assertEqual(result["error_code"], "EMPTY_PLAN")

    def test_cli_invocation_fresh_process(self) -> None:
        """Fresh-process CLI execution prints the worked-example JSON and exits 0."""
        script = Path(__file__).resolve().parent / "example.py"
        proc = subprocess.run(
            [sys.executable, str(script)],
            capture_output=True,
            text=True,
            check=True,
        )
        payload = json.loads(proc.stdout)
        self.assertTrue(payload["accepted"])
        self.assertEqual(payload["stage_order"], ["export", "quantize", "benchmark"])


if __name__ == "__main__":
    unittest.main()
