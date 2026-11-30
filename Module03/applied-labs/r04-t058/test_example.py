"""Unit and invariant tests for R04-T058 environment preflight state trace."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

from example import (
    redact_secrets_with_count,
    run_preflight_pipeline,
    verify_trace_invariant,
)


class PreflightStateTraceTests(unittest.TestCase):
    def setUp(self):
        self.valid_config = {
            "model_path": "./models/phi4-mini.gguf",
            "runtime_port": 8080,
            "api_key": "sk-secret-demo-token-12345",
        }
        self.required_fields = ["model_path", "runtime_port"]
        self.required_execs = ["python3"]

    def test_complete_fixture_records_passing_state_trace(self):
        result = run_preflight_pipeline(
            config=self.valid_config,
            required_execs=self.required_execs,
            required_fields=self.required_fields,
        )

        self.assertEqual(result["status"], "pass")
        trace = result["state_trace"]
        self.assertEqual(len(trace), 3)

        # Step 1: Executable check
        self.assertEqual(trace[0]["step_index"], 1)
        self.assertEqual(trace[0]["status"], "pass")
        self.assertIn("python3", trace[0]["verified"])

        # Step 2: Config fields check
        self.assertEqual(trace[1]["step_index"], 2)
        self.assertEqual(trace[1]["status"], "pass")
        self.assertEqual(trace[1]["verified_fields"], self.required_fields)

        # Step 3: Secret sanitization
        self.assertEqual(trace[2]["step_index"], 3)
        self.assertEqual(trace[2]["status"], "pass")
        self.assertEqual(trace[2]["raw_secrets_exposed"], 0)

        # Invariant check
        self.assertTrue(result["invariant_verification"]["holds"])

    def test_missing_executable_records_step1_failure_and_invariant(self):
        result = run_preflight_pipeline(
            config=self.valid_config,
            required_execs=["non_existent_binary_tool_xyz"],
            required_fields=self.required_fields,
        )

        self.assertEqual(result["status"], "failure")
        self.assertEqual(result["failure_type"], "missing_executable")

        trace = result["state_trace"]
        self.assertEqual(trace[0]["status"], "fail")
        self.assertEqual(trace[0]["missing"], ["non_existent_binary_tool_xyz"])
        self.assertTrue(result["invariant_verification"]["holds"])

    def test_missing_config_field_records_step2_failure_and_invariant(self):
        incomplete_cfg = {"runtime_port": 8080}
        result = run_preflight_pipeline(
            config=incomplete_cfg,
            required_execs=self.required_execs,
            required_fields=["model_path", "runtime_port"],
        )

        self.assertEqual(result["status"], "failure")
        self.assertEqual(result["failure_type"], "missing_config_field")

        trace = result["state_trace"]
        self.assertEqual(trace[0]["status"], "pass")  # executables passed
        self.assertEqual(trace[1]["status"], "fail")  # field check failed
        self.assertEqual(trace[1]["missing_fields"], ["model_path"])
        self.assertTrue(result["invariant_verification"]["holds"])

    def test_secret_redaction_never_leaks_raw_values(self):
        secret_token = "raw_confidential_session_secret_9999"
        config = {
            "model_path": "./models/phi4.gguf",
            "runtime_port": 8080,
            "auth_token": secret_token,
        }
        result = run_preflight_pipeline(
            config=config,
            required_execs=self.required_execs,
            required_fields=self.required_fields,
        )
        serialized = json.dumps(result)
        self.assertNotIn(secret_token, serialized)
        self.assertEqual(result["sanitized_config"]["auth_token"], "***REDACTED***")

    def test_trace_invariant_detector_catches_inconsistencies(self):
        # Construct an inconsistent result where steps pass but status is failure
        corrupted = {
            "status": "failure",
            "failure_type": "missing_executable",
            "state_trace": [
                {"step_index": 1, "status": "pass"},
                {"step_index": 2, "status": "pass"},
            ],
        }
        holds, msg = verify_trace_invariant(corrupted)
        self.assertFalse(holds)
        self.assertIn("Invariant violation", msg)

    def test_cli_execution_fresh_process(self):
        script = Path(__file__).with_name("example.py")
        cfg_valid = json.dumps({"model_path": "./models/phi4.gguf", "runtime_port": 8080})
        res = subprocess.run(
            [sys.executable, str(script), "--config", cfg_valid, "--required-execs", "python3"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["status"], "pass")
        self.assertTrue(data["invariant_verification"]["holds"])


if __name__ == "__main__":
    unittest.main()
