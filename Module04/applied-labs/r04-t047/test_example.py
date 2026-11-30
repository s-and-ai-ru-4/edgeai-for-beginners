"""Unit, lesson-grounding, and CLI recovery tests for R04-T047 Apple MLX preflight."""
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
    DEFAULT_FAILURE_RECOVERY_SEQUENCE,
    DEFAULT_LESSON_PATH,
    check_platform_manifest,
    evaluate_failure_and_recovery,
    load_lesson_requirements,
)


class AppleMLXPlatformCheckTests(unittest.TestCase):
    def test_requirements_read_directly_from_lesson_markdown(self) -> None:
        self.assertTrue(DEFAULT_LESSON_PATH.is_file())
        reqs = load_lesson_requirements(DEFAULT_LESSON_PATH)
        self.assertEqual(reqs["lesson_file"], "Module04/05.AppleMLX.md")
        self.assertEqual(reqs["required_os"], "macos")
        self.assertEqual(reqs["min_os_version"], [13, 0])
        self.assertEqual(reqs["required_architectures"], ["arm", "arm64"])
        self.assertEqual(reqs["required_backends"], ["mlx", "mlx-lm"])

        lesson_text = DEFAULT_LESSON_PATH.read_text(encoding="utf-8")
        for record in reqs["recorded_requirements"]:
            self.assertIn(record["text"], lesson_text)

    def test_matching_fixture_passes_independently_of_host_hardware(self) -> None:
        reqs = load_lesson_requirements(DEFAULT_LESSON_PATH)
        # Prove checker ignores real host hardware even if platform probes would report x86_64/Linux
        with mock.patch("platform.system", side_effect=AssertionError("Must not inspect host OS")), \
             mock.patch("platform.machine", side_effect=AssertionError("Must not inspect host machine")), \
             mock.patch("platform.processor", side_effect=AssertionError("Must not inspect host processor")):
            result = check_platform_manifest(
                {
                    "case_id": "valid_apple_silicon",
                    "os": "macOS",
                    "os_version": "14.5",
                    "architecture": "arm64",
                    "backend": "mlx",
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
            "Module04/05.AppleMLX.md",
        )

    def test_changed_architecture_fails_with_mismatched_field(self) -> None:
        result = check_platform_manifest(
            {
                "case_id": "rosetta_x86",
                "os": "macOS",
                "os_version": "14.5",
                "architecture": "i386",
                "backend": "mlx",
            }
        )
        self.assertEqual(result["status"], "fail")
        self.assertFalse(result["compatible"])
        self.assertEqual(result["error_code"], "PLATFORM_MISMATCH")
        self.assertEqual(result["mismatched_fields"], ["architecture"])
        self.assertEqual(result["missing_fields"], [])
        self.assertIn("Rosetta", result["diagnostics"][0]["detail"])

    def test_missing_capability_reported_rather_than_guessed(self) -> None:
        result = check_platform_manifest(
            {
                "case_id": "missing_backend",
                "os": "macOS",
                "os_version": "14.5",
                "architecture": "arm64",
            }
        )
        self.assertEqual(result["status"], "fail")
        self.assertFalse(result["compatible"])
        self.assertFalse(result["guessed_missing_capabilities"])
        self.assertEqual(result["error_code"], "MISSING_CAPABILITY")
        self.assertEqual(result["missing_fields"], ["backend"])
        self.assertEqual(result["mismatched_fields"], [])
        self.assertIn("refusing to guess", result["diagnostics"][0]["detail"])

    def test_boundary_min_os_version_and_below_min(self) -> None:
        boundary_pass = check_platform_manifest(
            {"os": "macOS", "os_version": "13.0", "architecture": "arm", "backend": "mlx-lm"}
        )
        self.assertTrue(boundary_pass["compatible"])

        below_min = check_platform_manifest(
            {"os": "macOS", "os_version": "12.7", "architecture": "arm64", "backend": "mlx"}
        )
        self.assertFalse(below_min["compatible"])
        self.assertEqual(below_min["mismatched_fields"], ["os_version"])

    def test_documented_failure_then_recovery_sequence(self) -> None:
        report = evaluate_failure_and_recovery(DEFAULT_FAILURE_RECOVERY_SEQUENCE)
        self.assertTrue(report["saw_documented_failure"])
        self.assertTrue(report["recovered_on_valid_input"])
        self.assertEqual(len(report["steps"]), 3)
        self.assertEqual(report["steps"][0]["status"], "fail")
        self.assertEqual(report["steps"][0]["missing_fields"], ["backend"])
        self.assertEqual(report["steps"][1]["status"], "fail")
        self.assertEqual(report["steps"][1]["mismatched_fields"], ["architecture"])
        self.assertEqual(report["steps"][2]["status"], "pass")
        self.assertTrue(report["steps"][2]["compatible"])

    def test_cli_fresh_process_pass_fail_and_sequence(self) -> None:
        script = str(LAB_DIR / "example.py")

        seq = subprocess.run(
            [sys.executable, script, "--sequence"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(seq.returncode, 0, msg=seq.stderr)
        seq_data = json.loads(seq.stdout)
        self.assertTrue(seq_data["recovered_on_valid_input"])

        bad_arch = {"os": "macOS", "os_version": "14.5", "architecture": "x86_64", "backend": "mlx"}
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
