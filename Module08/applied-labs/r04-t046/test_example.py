"""Unit and worked-example regression tests for R04-T046 preflight report."""
from __future__ import annotations

import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from example import REDACTED_VALUE, WORKED_FIXTURE, run_preflight  # noqa: E402


def _extract_marked_json(markdown: str, start_marker: str, end_marker: str) -> str:
    pattern = re.compile(
        re.escape(start_marker) + r"\s*```json\s*(.*?)\s*```\s*" + re.escape(end_marker),
        re.DOTALL,
    )
    match = pattern.search(markdown)
    if not match:
        raise AssertionError(f"Could not locate JSON block between {start_marker} and {end_marker}.")
    return match.group(1)


class FoundryPreflightTests(unittest.TestCase):
    def test_published_worked_example_regression(self) -> None:
        readme_text = (LAB_DIR / "README.md").read_text(encoding="utf-8")
        published_input = json.loads(
            _extract_marked_json(readme_text, "<!-- worked-input-start -->", "<!-- worked-input-end -->")
        )
        published_output_text = _extract_marked_json(
            readme_text, "<!-- worked-output-start -->", "<!-- worked-output-end -->"
        ).strip()

        self.assertEqual(published_input, WORKED_FIXTURE)

        proc_worked = subprocess.run(
            [sys.executable, str(LAB_DIR / "example.py"), "--worked"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc_worked.returncode, 0, msg=proc_worked.stderr)
        self.assertEqual(proc_worked.stdout.strip(), published_output_text)
        self.assertNotIn("canary-secret-value-9482", proc_worked.stdout)
        self.assertNotIn("canary-secret-value-9482", proc_worked.stderr)

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            json.dump(published_input, handle)
            tmp_path = handle.name
        try:
            proc_fixture = subprocess.run(
                [sys.executable, str(LAB_DIR / "example.py"), "--fixture", tmp_path],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_fixture.returncode, 0, msg=proc_fixture.stderr)
            self.assertEqual(proc_fixture.stdout.strip(), published_output_text)
        finally:
            os.unlink(tmp_path)

    def test_missing_executable_and_absent_config_produce_separate_actionable_failures(self) -> None:
        secret_canary = "super-secret-azure-key-7731"
        fixture: Dict[str, Any] = {
            "required_executables": ["foundry", "python"],
            "available_executables": {"python": "/mock/bin/python3"},
            "required_config_fields": ["MODEL", "BASE_URL", "AZURE_OPENAI_API_KEY"],
            "secret_fields": ["AZURE_OPENAI_API_KEY"],
            "config": {
                "MODEL": "phi-4-mini",
                "AZURE_OPENAI_API_KEY": secret_canary,
            },
        }
        report = run_preflight(fixture)
        self.assertEqual(report["status"], "failed")
        self.assertTrue(report["read_only"])
        self.assertFalse(report["install_attempted"])
        self.assertFalse(report["network_contacted"])
        self.assertEqual(report["missing_executables"], ["foundry"])
        self.assertEqual(report["missing_config_fields"], ["BASE_URL"])
        self.assertEqual(len(report["failures"]), 2)

        by_code = {item["code"]: item for item in report["failures"]}
        self.assertIn("MISSING_EXECUTABLE", by_code)
        self.assertIn("MISSING_CONFIG_FIELD", by_code)
        self.assertEqual(by_code["MISSING_EXECUTABLE"]["category"], "missing_executable")
        self.assertEqual(by_code["MISSING_EXECUTABLE"]["target"], "foundry")
        self.assertTrue(by_code["MISSING_EXECUTABLE"]["action"])
        self.assertEqual(by_code["MISSING_CONFIG_FIELD"]["category"], "missing_config_field")
        self.assertEqual(by_code["MISSING_CONFIG_FIELD"]["target"], "BASE_URL")
        self.assertTrue(by_code["MISSING_CONFIG_FIELD"]["action"])

        serialized = json.dumps(report)
        self.assertNotIn(secret_canary, serialized)
        azure_entry = next(f for f in report["config_fields"] if f["name"] == "AZURE_OPENAI_API_KEY")
        self.assertTrue(azure_entry["present"])
        self.assertTrue(azure_entry["sensitive"])
        self.assertEqual(azure_entry["value"], REDACTED_VALUE)

    def test_secret_never_printed_even_when_other_checks_fail_in_cli(self) -> None:
        secret_canary = "do-not-leak-token-5519"
        fixture = {
            "required_executables": ["foundry"],
            "available_executables": {},
            "required_config_fields": ["MODEL", "CUSTOM_AUTH_TOKEN"],
            "config": {"CUSTOM_AUTH_TOKEN": secret_canary},
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            json.dump(fixture, handle)
            tmp_path = handle.name
        try:
            proc = subprocess.run(
                [sys.executable, str(LAB_DIR / "example.py"), "--fixture", tmp_path],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn(secret_canary, proc.stdout)
            self.assertNotIn(secret_canary, proc.stderr)
            parsed = json.loads(proc.stdout)
            self.assertEqual(parsed["missing_executables"], ["foundry"])
            self.assertEqual(parsed["missing_config_fields"], ["MODEL"])
        finally:
            os.unlink(tmp_path)

    def test_boundary_blank_config_value_and_temp_search_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            bin_dir = Path(tmpdir) / "bin"
            bin_dir.mkdir()
            stub = bin_dir / "foundry"
            stub.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            stub.chmod(stub.stat().st_mode | stat.S_IXUSR)

            fixture = {
                "required_executables": ["foundry"],
                "executable_search_path": str(bin_dir),
                "required_config_fields": ["MODEL", "API_KEY"],
                "config": {"MODEL": "   ", "API_KEY": "secret-val"},
            }
            report = run_preflight(fixture)
            self.assertEqual(report["status"], "failed")
            self.assertEqual(report["missing_executables"], [])
            self.assertEqual(report["missing_config_fields"], ["MODEL"])
            self.assertTrue(report["executables"][0]["found"])
            self.assertEqual(json.loads(json.dumps(report))["config_fields"][1]["value"], REDACTED_VALUE)

    def test_invalid_fixture_returns_nonzero_exit(self) -> None:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            handle.write('{"required_executables": "not-a-list", "config": {}}')
            tmp_path = handle.name
        try:
            proc = subprocess.run(
                [sys.executable, str(LAB_DIR / "example.py"), "--fixture", tmp_path],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            err_data = json.loads(proc.stderr)
            self.assertEqual(err_data["error_code"], "INVALID_FIXTURE")
        finally:
            os.unlink(tmp_path)


if __name__ == "__main__":
    unittest.main()
