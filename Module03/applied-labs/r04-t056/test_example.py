"""Unit tests for R04-T056 local environment preflight with failure and recovery."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

from example import (
    check_config_fields,
    check_executables,
    redact_secrets,
    run_failure_recovery_flow,
    run_preflight,
)


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.valid_config = {
            "model_path": "./models/phi4.gguf",
            "runtime_port": 8080,
            "api_key": "sk-super-secret-key-12345",
            "auth_token": "token-xyz-secret-67890",
        }
        self.required_fields = ["model_path", "runtime_port"]
        self.required_execs = ["python3"]

    def test_complete_fixture_passes(self):
        res = run_preflight(
            config=self.valid_config,
            required_execs=self.required_execs,
            required_fields=self.required_fields,
        )
        self.assertEqual(res["status"], "pass")
        self.assertIn("All required executables and configuration fields are verified", res["message"])
        self.assertEqual(res["config"]["api_key"], "***REDACTED***")
        self.assertEqual(res["config"]["auth_token"], "***REDACTED***")
        self.assertEqual(res["config"]["model_path"], "./models/phi4.gguf")

    def test_missing_executable_gives_actionable_failure(self):
        res = run_preflight(
            config=self.valid_config,
            required_execs=["non_existent_binary_xyz_123"],
            required_fields=self.required_fields,
        )
        self.assertEqual(res["status"], "failure")
        self.assertEqual(res["failure_type"], "missing_executable")
        self.assertIn("non_existent_binary_xyz_123", res["missing_executables"])
        self.assertIn("Action: install required software or update PATH", res["message"])

    def test_absent_config_field_gives_actionable_failure(self):
        incomplete_cfg = {
            "runtime_port": 8080,
            "api_key": "sk-super-secret-key-12345",
        }
        res = run_preflight(
            config=incomplete_cfg,
            required_execs=self.required_execs,
            required_fields=["model_path", "runtime_port"],
        )
        self.assertEqual(res["status"], "failure")
        self.assertEqual(res["failure_type"], "missing_config_field")
        self.assertEqual(res["missing_fields"], ["model_path"])
        self.assertIn("Action: supply missing keys in configuration", res["message"])

    def test_secrets_never_printed_or_leaked(self):
        secret_value = "unredacted_private_key_payload_98765"
        config = {
            "model_path": "./models/phi4.gguf",
            "runtime_port": 8080,
            "private_key": secret_value,
        }
        res = run_preflight(
            config=config,
            required_execs=self.required_execs,
            required_fields=self.required_fields,
        )
        serialized = json.dumps(res)
        self.assertNotIn(secret_value, serialized)
        self.assertEqual(res["config"]["private_key"], "***REDACTED***")

    def test_failure_and_recovery_flow(self):
        invalid_cfg = {"runtime_port": 8080}
        recovered_cfg = {"model_path": "./models/phi4.gguf", "runtime_port": 8080}
        flow = run_failure_recovery_flow(
            invalid_config=invalid_cfg,
            recovered_config=recovered_cfg,
            required_execs=self.required_execs,
            required_fields=["model_path", "runtime_port"],
        )
        self.assertEqual(flow["initial_attempt"]["result"]["status"], "failure")
        self.assertEqual(flow["initial_attempt"]["result"]["failure_type"], "missing_config_field")
        self.assertEqual(flow["recovery_attempt"]["result"]["status"], "pass")
        self.assertTrue(flow["recovery_attempt"]["recovered"])

    def test_cli_execution_pass_and_failure_exit_codes(self):
        script = Path(__file__).with_name("example.py")

        # 1. Successful run exits 0
        cfg_valid = json.dumps({"model_path": "/tmp/model.gguf", "runtime_port": 8080})
        p_ok = subprocess.run(
            [sys.executable, str(script), "--config", cfg_valid, "--required-execs", "python3"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_ok.returncode, 0, p_ok.stderr)
        data_ok = json.loads(p_ok.stdout)
        self.assertEqual(data_ok["status"], "pass")

        # 2. Missing field exits non-zero (exit code 2)
        cfg_invalid = json.dumps({"runtime_port": 8080})
        p_fail = subprocess.run(
            [sys.executable, str(script), "--config", cfg_invalid, "--required-execs", "python3"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_fail.returncode, 2)
        data_fail = json.loads(p_fail.stdout)
        self.assertEqual(data_fail["status"], "failure")
        self.assertEqual(data_fail["failure_type"], "missing_config_field")


if __name__ == "__main__":
    unittest.main()
