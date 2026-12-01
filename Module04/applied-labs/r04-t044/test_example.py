"""Tests for the optimization-stage ordering example (Python 3 standard library only).

Run from the repository root:

    python3 -m unittest discover -s Module04/applied-labs/r04-t044 -p "test_*.py"
"""

import unittest

from example import (
    DeterministicAdapter,
    PlanValidationError,
    run_plan,
    validate_plan,
)

ACCEPTED = [
    {"stage": "export", "input": "base-model", "output": "export-1"},
    {"stage": "quantize", "input": "export-1", "output": "quantize-1"},
    {"stage": "benchmark", "input": "quantize-1", "output": "benchmark-1"},
]


class NormalPlanTest(unittest.TestCase):
    def test_ordered_plan_is_accepted(self):
        self.assertEqual(
            validate_plan(ACCEPTED),
            [
                ("export", "base-model", "export-1"),
                ("quantize", "export-1", "quantize-1"),
                ("benchmark", "quantize-1", "benchmark-1"),
            ],
        )

    def test_runner_records_input_and_output_artifact_ids(self):
        records = run_plan(ACCEPTED, DeterministicAdapter())

        self.assertEqual(
            [(r.stage, r.input_artifact_id, r.output_artifact_id) for r in records],
            [
                ("export", "base-model", "export-1"),
                ("quantize", "export-1", "quantize-1"),
                ("benchmark", "quantize-1", "benchmark-1"),
            ],
        )

    def test_artifacts_flow_through_the_adapter_only(self):
        adapter = DeterministicAdapter()
        records = run_plan(ACCEPTED, adapter)

        self.assertEqual(
            adapter.calls,
            [("export", "base-model"), ("quantize", "export-1"), ("benchmark", "quantize-1")],
        )
        # The runner never invents IDs itself; it stores what the adapter returned.
        self.assertEqual([r.output_artifact_id for r in records], [c[0] + "-1" for c in adapter.calls])


class BoundaryPlanTest(unittest.TestCase):
    def test_single_stage_plan_is_accepted(self):
        records = run_plan(
            [{"stage": "export", "input": "base-model", "output": "export-1"}],
            DeterministicAdapter(),
        )

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].output_artifact_id, "export-1")

    def test_empty_plan_is_accepted_with_no_stages(self):
        adapter = DeterministicAdapter()

        self.assertEqual(validate_plan([]), [])
        self.assertEqual(run_plan([], adapter), [])
        self.assertEqual(adapter.calls, [])

    def test_extra_initial_artifact_can_be_the_entry_point(self):
        records = run_plan(
            [{"stage": "benchmark", "input": "quantized-ir", "output": "benchmark-1"}],
            DeterministicAdapter(),
            initial_artifacts=("base-model", "quantized-ir"),
        )

        self.assertEqual(records[0].input_artifact_id, "quantized-ir")


class FailurePlanTest(unittest.TestCase):
    def test_benchmark_before_quantize_is_rejected(self):
        plan = [
            {"stage": "export", "input": "base-model", "output": "export-1"},
            {"stage": "benchmark", "input": "export-1", "output": "benchmark-1"},
            {"stage": "quantize", "input": "export-1", "output": "quantize-1"},
        ]

        with self.assertRaises(PlanValidationError) as caught:
            validate_plan(plan)
        self.assertIn("cannot follow", str(caught.exception))

    def test_quantize_before_export_is_rejected(self):
        plan = [
            {"stage": "quantize", "input": "base-model", "output": "quantize-1"},
            {"stage": "export", "input": "base-model", "output": "export-1"},
        ]

        with self.assertRaises(PlanValidationError) as caught:
            validate_plan(plan)
        self.assertIn("cannot follow", str(caught.exception))

    def test_unknown_artifact_reference_is_rejected(self):
        plan = [{"stage": "export", "input": "mystery-model", "output": "export-1"}]

        with self.assertRaises(PlanValidationError) as caught:
            validate_plan(plan)
        self.assertIn("unknown artifact", str(caught.exception))

    def test_artifact_produced_later_is_not_known_yet(self):
        # export-1 is only produced by the export stage, so quantize cannot use it first.
        plan = [{"stage": "quantize", "input": "export-1", "output": "quantize-1"}]

        with self.assertRaises(PlanValidationError):
            validate_plan(plan)

    def test_rejected_plan_never_calls_the_adapter(self):
        adapter = DeterministicAdapter()
        plan = [
            {"stage": "benchmark", "input": "base-model", "output": "benchmark-1"},
            {"stage": "quantize", "input": "base-model", "output": "quantize-1"},
        ]

        with self.assertRaises(PlanValidationError):
            run_plan(plan, adapter)
        self.assertEqual(adapter.calls, [])

    def test_adapter_that_ignores_the_declared_id_is_rejected(self):
        def untidy_adapter(stage, input_artifact_id):  # returns a different name
            return f"{stage}_output"

        with self.assertRaises(RuntimeError) as caught:
            run_plan([{"stage": "export", "input": "base-model", "output": "export-1"}], untidy_adapter)
        self.assertIn("declared artifact", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
