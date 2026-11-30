"""Unit, lesson-grounding, and scenario-assessment tests for R04-T048 QNN preflight."""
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
    run_scenario_assessment,
)


class QualcommQNNPlatformCheckTests(unittest.TestCase):
    def test_requirements_read_directly_from_lesson_markdown(self) -> None:
        self.assertTrue(DEFAULT_LESSON_PATH.is_file())
        reqs = load_lesson_requirements(DEFAULT_LESSON_PATH)
        self.assertEqual(reqs["lesson_file"], "Module04/07.QualcommQNN.md")
        self.assertEqual(reqs["supported_os"], ["linux", "windows"])
        self.assertEqual(reqs["supported_architectures"], ["x86_64", "aarch64"])
        self.assertEqual(reqs["supported_backends"], ["htp", "gpu", "cpu"])

        lesson_text = DEFAULT_LESSON_PATH.read_text(encoding="utf-8")
        for record in reqs["recorded_requirements"]:
            self.assertIn(record["text"], lesson_text)

    def test_matching_fixture_passes_independently_of_host_hardware(self) -> None:
        reqs = load_lesson_requirements(DEFAULT_LESSON_PATH)
        with mock.patch("platform.system", side_effect=AssertionError("Must not probe host OS")), \
             mock.patch("platform.machine", side_effect=AssertionError("Must not probe host arch")):
            result = check_platform_manifest(
                {
                    "case_id": "windows_aarch64_gpu",
                    "os": "Windows",
                    "architecture": "aarch64",
                    "backend": "gpu",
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
            "Module04/07.QualcommQNN.md",
        )

    def test_changed_architecture_fails_with_mismatched_field(self) -> None:
        result = check_platform_manifest(
            {
                "case_id": "unsupported_armv7l",
                "os": "linux",
                "architecture": "armv7l",
                "backend": "htp",
            }
        )
        self.assertEqual(result["status"], "fail")
        self.assertFalse(result["compatible"])
        self.assertEqual(result["error_code"], "PLATFORM_MISMATCH")
        self.assertEqual(result["mismatched_fields"], ["architecture"])
        self.assertEqual(result["missing_fields"], [])

    def test_missing_capability_is_reported_rather_than_guessed(self) -> None:
        result = check_platform_manifest(
            {
                "case_id": "missing_backend",
                "os": "linux",
                "architecture": "x86_64",
            }
        )
        self.assertEqual(result["status"], "fail")
        self.assertFalse(result["compatible"])
        self.assertFalse(result["guessed_missing_capabilities"])
        self.assertEqual(result["error_code"], "MISSING_CAPABILITY")
        self.assertEqual(result["missing_fields"], ["backend"])
        self.assertEqual(result["mismatched_fields"], [])

    def test_boundary_unsupported_os_and_blank_field(self) -> None:
        macos_res = check_platform_manifest(
            {"os": "macOS", "architecture": "aarch64", "backend": "cpu"}
        )
        self.assertFalse(macos_res["compatible"])
        self.assertEqual(macos_res["mismatched_fields"], ["os"])

        blank_arch = check_platform_manifest(
            {"os": "linux", "architecture": "   ", "backend": "htp"}
        )
        self.assertFalse(blank_arch["compatible"])
        self.assertEqual(blank_arch["missing_fields"], ["architecture"])

    def test_three_applied_questions_with_rationales_and_executable_checks(self) -> None:
        assessment = run_scenario_assessment()
        self.assertTrue(assessment["all_checks_passed"])
        questions = assessment["questions"]
        self.assertEqual([q["id"] for q in questions], ["Q1", "Q2", "Q3"])
        self.assertEqual(
            [q["category"] for q in questions],
            ["predict_output", "diagnose_failure", "choose_boundary_policy"],
        )
        for item in questions:
            self.assertTrue(item["check_passed"], msg=f"{item['id']} check failed")
            self.assertTrue(item["rationale"].strip())
            self.assertTrue(item["answer"])

        self.assertEqual(questions[2]["answer"]["chosen_policy"], "B_fail_closed_report_missing")

    def test_cli_fresh_process_assess_and_fixture_exit_codes(self) -> None:
        script = str(LAB_DIR / "example.py")

        assess = subprocess.run(
            [sys.executable, script, "--assess"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(assess.returncode, 0, msg=assess.stderr)
        assess_data = json.loads(assess.stdout)
        self.assertTrue(assess_data["all_checks_passed"])

        bad_arch = {"os": "linux", "architecture": "riscv64", "backend": "cpu"}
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
