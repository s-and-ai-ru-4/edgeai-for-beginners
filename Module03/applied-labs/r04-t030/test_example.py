import json
from pathlib import Path
import subprocess
import sys
import unittest

from example import preflight


class PreflightTests(unittest.TestCase):
    def test_preflight_retains_prefix_and_reports_truncation(self):
        result = preflight("one two three four", 3)

        self.assertEqual(result["retained_tokens"], ["one", "two", "three"])
        self.assertEqual(result["input_token_count"], 4)
        self.assertEqual(result["retained_token_count"], 3)
        self.assertTrue(result["truncated"])
        self.assertEqual(result["removed_token_count"], 1)

    def test_preflight_empty_input_retains_no_tokens(self):
        result = preflight("", 3)

        self.assertEqual(result["retained_tokens"], [])
        self.assertEqual(result["input_token_count"], 0)
        self.assertEqual(result["retained_token_count"], 0)
        self.assertFalse(result["truncated"])
        self.assertEqual(result["removed_token_count"], 0)

    def test_preflight_rejects_negative_budget(self):
        with self.assertRaisesRegex(ValueError, "budget must be non-negative"):
            preflight("one", -1)

    def test_cli_rejects_negative_budget(self):
        script = Path(__file__).with_name("example.py")
        result = subprocess.run(
            [sys.executable, str(script), "--prompt", "one", "--budget", "-1"],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("budget must be non-negative", result.stderr)

    def test_cli_outputs_json_for_empty_input(self):
        script = Path(__file__).with_name("example.py")
        result = subprocess.run(
            [sys.executable, str(script), "--prompt", "", "--budget", "3"],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["retained_tokens"], [])


if __name__ == "__main__":
    unittest.main()
