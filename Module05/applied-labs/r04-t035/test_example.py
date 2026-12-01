"""Unit tests for R04-T035 typed tool dispatch and baseline/refactor equivalence."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

from example import dispatch_tool, dispatch_tool_baseline


class TestTypedToolDispatch(unittest.TestCase):
    """Normal, boundary, failure, and before/after equivalence tests."""

    FIXTURES = [
        '{"tool": "add", "args": {"a": 2, "b": 3}}',
        '{"tool": "multiply", "args": {"a": 2, "b": 3}}',
        '{"tool": "divide", "args": {"a": 2, "b": 3}}',
        '{"tool": "add", "args": {"a": "2", "b": 3}}',
        '{"tool": "add", "args": {"a": true, "b": 3}}',
        '{"tool": "add", "args": {"a": 0, "b": -5.5}}',
        "{not-json",
    ]

    def test_add_and_multiply_success(self) -> None:
        """add(2,3) -> 5 and multiply(2,3) -> 6."""
        add_res = dispatch_tool('{"tool": "add", "args": {"a": 2, "b": 3}}')
        mul_res = dispatch_tool('{"tool": "multiply", "args": {"a": 2, "b": 3}}')
        self.assertTrue(add_res["ok"])
        self.assertEqual(add_res["result"], 5)
        self.assertTrue(mul_res["ok"])
        self.assertEqual(mul_res["result"], 6)

    def test_unknown_tool_and_string_arg_return_structured_errors(self) -> None:
        """Unknown tool and string 'a' return structured errors without executing tools."""
        log: list[str] = []
        unknown = dispatch_tool('{"tool": "subtract", "args": {"a": 2, "b": 3}}', log)
        bad_type = dispatch_tool('{"tool": "add", "args": {"a": "2", "b": 3}}', log)
        self.assertFalse(unknown["ok"])
        self.assertEqual(unknown["error"]["code"], "UNKNOWN_TOOL")
        self.assertFalse(bad_type["ok"])
        self.assertEqual(bad_type["error"]["code"], "INVALID_ARG_TYPE")
        self.assertEqual(log, [])

    def test_before_after_equivalence_on_all_fixtures(self) -> None:
        """Baseline and refactored dispatchers produce identical outputs and execution logs."""
        for raw in self.FIXTURES:
            baseline_log: list[str] = []
            refactored_log: list[str] = []
            before = dispatch_tool_baseline(raw, baseline_log)
            after = dispatch_tool(raw, refactored_log)
            self.assertEqual(before, after)
            self.assertEqual(baseline_log, refactored_log)

    def test_cli_invocation_fresh_process(self) -> None:
        """Fresh-process CLI execution prints 4 fixture results and exits 0."""
        script = Path(__file__).resolve().parent / "example.py"
        proc = subprocess.run(
            [sys.executable, str(script)],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(len(data), 4)
        self.assertEqual(data[0]["result"], 5)
        self.assertEqual(data[1]["result"], 6)
        self.assertFalse(data[2]["ok"])
        self.assertFalse(data[3]["ok"])


if __name__ == "__main__":
    unittest.main()
