import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

from example import assert_result_matches_trace, evaluate_manifest


SCRIPT = Path(__file__).with_name("example.py")


class EligibilityTests(unittest.TestCase):
    def test_default_fixture_and_trace_invariant(self):
        result = evaluate_manifest()

        self.assertEqual(["fixture-a"], result["eligible_model_ids"])
        self.assertEqual(
            [
                {
                    "id": "fixture-b",
                    "reasons": ["requires 8 GB RAM; budget is 6 GB"],
                }
            ],
            result["excluded_models"],
        )
        self.assertEqual(
            [
                "manifest_loaded",
                "requirements_set",
                "eligibility_evaluated",
                "result_assembled",
            ],
            [step["step"] for step in result["steps"]],
        )
        assert_result_matches_trace(result)

    def test_exact_ram_and_context_boundary_is_inclusive(self):
        result = evaluate_manifest(ram_budget_gb=8, requested_context_tokens=4096)

        self.assertEqual(["fixture-b"], result["eligible_model_ids"])
        self.assertEqual(
            [
                {
                    "id": "fixture-a",
                    "reasons": ["supports 2048 context tokens; 4096 requested"],
                }
            ],
            result["excluded_models"],
        )
        assert_result_matches_trace(result)

    def test_trace_invariant_rejects_a_deliberately_wrong_result(self):
        wrong_result = copy.deepcopy(evaluate_manifest())
        wrong_result["eligible_model_ids"].append("fixture-b")

        with self.assertRaisesRegex(AssertionError, "does not match"):
            assert_result_matches_trace(wrong_result)

    def test_invalid_requirements_fail_in_a_fresh_process(self):
        completed = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--ram-budget-gb",
                "-1",
                "--requested-context-tokens",
                "1024",
            ],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertNotEqual(0, completed.returncode)
        self.assertIn("RAM budget cannot be negative", completed.stderr)

    def test_context_requirement_can_exclude_a_model(self):
        result = evaluate_manifest(ram_budget_gb=8, requested_context_tokens=4097)

        self.assertEqual([], result["eligible_model_ids"])
        self.assertEqual(
            [
                {
                    "id": "fixture-a",
                    "reasons": ["supports 2048 context tokens; 4097 requested"],
                },
                {
                    "id": "fixture-b",
                    "reasons": ["supports 4096 context tokens; 4097 requested"],
                },
            ],
            result["excluded_models"],
        )
        assert_result_matches_trace(result)

    def test_cli_prints_json(self):
        completed = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual(
            ["fixture-a"], json.loads(completed.stdout)["eligible_model_ids"]
        )


if __name__ == "__main__":
    unittest.main()
