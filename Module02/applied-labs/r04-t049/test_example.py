"""Unit, lesson-grounding, and evaluation experiment tests for R04-T049 Phi-Silica."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import (  # noqa: E402
    DEFAULT_LESSON_PATH,
    check_platform_manifest,
    load_lesson_requirements,
    run_controlled_experiment,
)


class PhiSilicaPlatformCheckTests(unittest.TestCase):
    def test_requirements_read_directly_from_lesson_markdown(self) -> None:
        self.assertTrue(DEFAULT_LESSON_PATH.is_file())
        reqs = load_lesson_requirements(DEFAULT_LESSON_PATH)
        self.assertEqual(reqs["lesson_file"], "Module02/06.phisilica.md")
        self.assertEqual(reqs["required_os"], ["windows-11"])
        self.assertEqual(reqs["required_architectures"], ["copilot-plus-npu"])
        self.assertIn("windows-ml", reqs["required_backends"])
        self.assertIn("directml", reqs["required_backends"])

        lesson_text = DEFAULT_LESSON_PATH.read_text(encoding="utf-8")
        for record in reqs["recorded_requirements"]:
            self.assertIn(record["text"], lesson_text)

    def test_matching_fixture_passes_independently_of_host_hardware(self) -> None:
        reqs = load_lesson_requirements(DEFAULT_LESSON_PATH)
        with mock.patch("platform.system", side_effect=AssertionError("Must not probe host OS")), \
             mock.patch("platform.machine", side_effect=AssertionError("Must not probe host arch")):
            result = check_platform_manifest(
                {
                    "case_id": "valid_copilot_plus_pc",
                    "os": "Windows 11",
                    "architecture": "copilot-plus-npu",
                    "backend": "DirectML",
                },
                lesson_requirements=reqs,
            )

        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["compatible"])
        self.assertTrue(result["hardware_independent"])
        self.assertEqual(result["mismatched_fields"], [])
        self.assertEqual(result["missing_fields"], [])
        self.assertEqual(
            result["lesson_requirement_record"]["lesson_file"],
            "Module02/06.phisilica.md",
        )

    def test_changed_architecture_fails_with_mismatched_field(self) -> None:
        result = check_platform_manifest(
            {
                "case_id": "non_npu_cpu_only",
                "os": "windows-11",
                "architecture": "cpu-only",
                "backend": "windows-ml",
            }
        )
        self.assertEqual(result["status"], "fail")
        self.assertFalse(result["compatible"])
        self.assertEqual(result["error_code"], "PLATFORM_MISMATCH")
        self.assertEqual(result["mismatched_fields"], ["architecture"])
        self.assertEqual(result["missing_fields"], [])

    def test_missing_capability_reported_rather_than_guessed(self) -> None:
        result = check_platform_manifest(
            {
                "case_id": "missing_backend",
                "os": "windows-11",
                "architecture": "copilot-plus-npu",
            }
        )
        self.assertEqual(result["status"], "fail")
        self.assertFalse(result["compatible"])
        self.assertFalse(result["guessed_missing_capabilities"])
        self.assertEqual(result["error_code"], "MISSING_CAPABILITY")
        self.assertEqual(result["missing_fields"], ["backend"])
        self.assertEqual(result["mismatched_fields"], [])

    def test_three_controlled_configurations_tradeoff_experiment(self) -> None:
        report = run_controlled_experiment()
        self.assertTrue(report["hardware_independent"])
        configs = {c["config_name"]: c for c in report["configurations"]}
        self.assertEqual(len(configs), 3)

        strict = configs["config_1_canonical_strict"]
        norm = configs["config_2_normalized_core"]
        audit = configs["config_3_normalized_with_unknown_audit"]

        self.assertEqual(strict["suite_size"], 8)
        self.assertEqual(strict["exact_contract_matches"], 7)
        self.assertEqual(strict["format_alias_rejections"], 1)
        self.assertEqual(strict["total_checks_executed"], 24)
        self.assertEqual(strict["total_unknowns_surfaced"], 0)

        self.assertEqual(norm["exact_contract_matches"], 8)
        self.assertEqual(norm["contract_correctness_rate"], 1.0)
        self.assertEqual(norm["total_checks_executed"], 24)
        self.assertEqual(norm["total_unknowns_surfaced"], 0)

        self.assertEqual(audit["exact_contract_matches"], 8)
        self.assertEqual(audit["contract_correctness_rate"], 1.0)
        self.assertEqual(audit["total_checks_executed"], 56)
        self.assertGreater(audit["total_unknowns_surfaced"], norm["total_unknowns_surfaced"])
        self.assertGreater(audit["case_outcomes_bytes"], norm["case_outcomes_bytes"])

    def test_cli_fresh_process_experiment_and_fixture_exit_codes(self) -> None:
        script = str(LAB_DIR / "example.py")

        exp = subprocess.run(
            [sys.executable, script, "--experiment"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(exp.returncode, 0, msg=exp.stderr)
        exp_data = json.loads(exp.stdout)
        self.assertEqual(len(exp_data["configurations"]), 3)

        bad_arch = {"os": "windows-11", "architecture": "x86_64-cpu-only", "backend": "windows-ml"}
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            json.dump(bad_arch, handle)
            tmp_path = handle.name
        try:
            fail_proc = subprocess.run(
                [sys.executable, script, "--fixture", tmp_path],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(fail_proc.returncode, 2)
            fail_data = json.loads(fail_proc.stdout)
            self.assertEqual(fail_data["mismatched_fields"], ["architecture"])
        finally:
            os.unlink(tmp_path)


if __name__ == "__main__":
    unittest.main()
