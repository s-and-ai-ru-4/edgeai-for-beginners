#!/usr/bin/env python3
"""Unit tests for the Module 08 R04-T032 local JSON tool-dispatch contract fixture."""

from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import example  # noqa: E402


class LocalToolDispatchContractTests(unittest.TestCase):
    """Verify valid, boundary, invalid, and isolation rules for local JSON calls."""

    def test_smallest_valid_add_and_multiply(self) -> None:
        add_dispatcher = example.LocalToolDispatcher()
        add_resp = add_dispatcher.dispatch_json(
            '{"tool": "add", "arguments": {"a": 2, "b": 3}}'
        )
        self.assertTrue(add_resp["ok"])
        self.assertEqual(add_resp["tool"], "add")
        self.assertEqual(add_resp["result"], 5)
        self.assertIs(type(add_resp["result"]), int)
        self.assertIsNone(add_resp["error"])
        self.assertEqual(
            [entry["tool"] for entry in add_dispatcher.execution_log], ["add"]
        )

        mul_dispatcher = example.LocalToolDispatcher()
        mul_resp = mul_dispatcher.dispatch_json(
            '{"tool": "multiply", "arguments": {"a": 2, "b": 3}}'
        )
        self.assertTrue(mul_resp["ok"])
        self.assertEqual(mul_resp["tool"], "multiply")
        self.assertEqual(mul_resp["result"], 6)
        self.assertIs(type(mul_resp["result"]), int)
        self.assertIsNone(mul_resp["error"])
        self.assertEqual(
            [entry["tool"] for entry in mul_dispatcher.execution_log], ["multiply"]
        )

    def test_numeric_boundary_valid_cases(self) -> None:
        cases = [
            ('{"tool": "add", "arguments": {"a": 0, "b": 0}}', "add", 0, int),
            ('{"tool": "multiply", "arguments": {"a": 0, "b": 5}}', "multiply", 0, int),
            ('{"tool": "add", "arguments": {"a": -1, "b": 1}}', "add", 0, int),
            (
                '{"tool": "multiply", "arguments": {"a": -2, "b": 3}}',
                "multiply",
                -6,
                int,
            ),
            ('{"tool": "add", "arguments": {"a": 0.5, "b": 1.5}}', "add", 2.0, float),
            (
                '{"tool": "multiply", "arguments": {"a": 2.5, "b": 4}}',
                "multiply",
                10.0,
                float,
            ),
        ]
        for raw_json, expected_tool, expected_result, expected_type in cases:
            with self.subTest(raw_json=raw_json):
                dispatcher = example.LocalToolDispatcher()
                resp = dispatcher.dispatch_json(raw_json)
                self.assertTrue(resp["ok"])
                self.assertEqual(resp["tool"], expected_tool)
                self.assertEqual(resp["result"], expected_result)
                self.assertIs(type(resp["result"]), expected_type)
                self.assertIsNone(resp["error"])
                self.assertEqual(
                    [entry["tool"] for entry in dispatcher.execution_log],
                    [expected_tool],
                )

    def test_unknown_tool_and_allowlist_boundaries(self) -> None:
        invalid_tools = ["divide", "ADD", " add ", "eval"]
        for tool_name in invalid_tools:
            with self.subTest(tool=tool_name):
                dispatcher = example.LocalToolDispatcher()
                raw = json.dumps({"tool": tool_name, "arguments": {"a": 2, "b": 3}})
                resp = dispatcher.dispatch_json(raw)
                self.assertFalse(resp["ok"])
                self.assertEqual(resp["tool"], tool_name)
                self.assertIsNone(resp["result"])
                self.assertIsNotNone(resp["error"])
                self.assertEqual(resp["error"]["code"], example.ERROR_UNKNOWN_TOOL)
                self.assertEqual(
                    resp["error"]["details"]["allowed_tools"], ["add", "multiply"]
                )
                self.assertEqual(dispatcher.execution_log, [])

    def test_string_a_and_non_numeric_argument_boundaries(self) -> None:
        bad_payloads = [
            ("string_a", '{"tool": "add", "arguments": {"a": "2", "b": 3}}', "a", "str"),
            (
                "string_b",
                '{"tool": "multiply", "arguments": {"a": 2, "b": "3"}}',
                "b",
                "str",
            ),
            ("bool_a", '{"tool": "add", "arguments": {"a": true, "b": 3}}', "a", "bool"),
            (
                "bool_b",
                '{"tool": "multiply", "arguments": {"a": 2, "b": false}}',
                "b",
                "bool",
            ),
            (
                "null_a",
                '{"tool": "add", "arguments": {"a": null, "b": 3}}',
                "a",
                "NoneType",
            ),
        ]
        for label, raw_json, expected_field, expected_type in bad_payloads:
            with self.subTest(case=label):
                dispatcher = example.LocalToolDispatcher()
                resp = dispatcher.dispatch_json(raw_json)
                self.assertFalse(resp["ok"])
                self.assertIsNone(resp["result"])
                self.assertEqual(resp["error"]["code"], example.ERROR_INVALID_ARGUMENTS)
                invalid_fields = resp["error"]["details"]["invalid_fields"]
                self.assertEqual(len(invalid_fields), 1)
                self.assertEqual(invalid_fields[0]["field"], expected_field)
                self.assertEqual(invalid_fields[0]["received_type"], expected_type)
                self.assertEqual(dispatcher.execution_log, [])

    def test_argument_schema_and_non_finite_boundaries(self) -> None:
        schema_failures = [
            '{"tool": "add", "arguments": {"a": 2}}',
            '{"tool": "add", "arguments": {"a": 2, "b": 3, "c": 4}}',
            '{"tool": "multiply", "arguments": [2, 3]}',
        ]
        for raw_json in schema_failures:
            with self.subTest(raw_json=raw_json):
                dispatcher = example.LocalToolDispatcher()
                resp = dispatcher.dispatch_json(raw_json)
                self.assertFalse(resp["ok"])
                self.assertEqual(resp["error"]["code"], example.ERROR_INVALID_ARGUMENTS)
                self.assertEqual(dispatcher.execution_log, [])

        for bad_float in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(bad_float=bad_float):
                dispatcher = example.LocalToolDispatcher()
                resp = dispatcher.dispatch_call(
                    {"tool": "add", "arguments": {"a": bad_float, "b": 1}}
                )
                self.assertFalse(resp["ok"])
                self.assertEqual(resp["error"]["code"], example.ERROR_INVALID_ARGUMENTS)
                self.assertEqual(dispatcher.execution_log, [])

    def test_malformed_json_and_request_envelope_errors(self) -> None:
        json_errors = [
            '{"tool": "add", "arguments": {"a": 2, "b":',
            '{"tool": "add", "arguments": {"a": NaN, "b": 3}}',
            '{"tool": "add", "arguments": {"a": Infinity, "b": 3}}',
        ]
        for raw_json in json_errors:
            with self.subTest(raw_json=raw_json):
                dispatcher = example.LocalToolDispatcher()
                resp = dispatcher.dispatch_json(raw_json)
                self.assertFalse(resp["ok"])
                self.assertEqual(resp["error"]["code"], example.ERROR_INVALID_JSON)
                self.assertEqual(dispatcher.execution_log, [])

        request_errors = [
            "[1, 2, 3]",
            '{"tool": "add"}',
            '{"tool": "add", "arguments": {"a": 2, "b": 3}, "extra": true}',
            '{"tool": "", "arguments": {"a": 2, "b": 3}}',
        ]
        for raw_json in request_errors:
            with self.subTest(raw_json=raw_json):
                dispatcher = example.LocalToolDispatcher()
                resp = dispatcher.dispatch_json(raw_json)
                self.assertFalse(resp["ok"])
                self.assertEqual(resp["error"]["code"], example.ERROR_INVALID_REQUEST)
                self.assertEqual(dispatcher.execution_log, [])

    def test_float_overflow_returns_structured_error(self) -> None:
        dispatcher = example.LocalToolDispatcher()
        resp = dispatcher.dispatch_json(
            '{"tool": "multiply", "arguments": {"a": 1e308, "b": 10.0}}'
        )
        self.assertFalse(resp["ok"])
        self.assertEqual(resp["tool"], "multiply")
        self.assertIsNone(resp["result"])
        self.assertEqual(resp["error"]["code"], example.ERROR_NUMERIC_OVERFLOW)

    def test_failed_call_cannot_execute_another_tool(self) -> None:
        invocations = []

        def spy_add(a: example.Number, b: example.Number) -> example.Number:
            invocations.append(("add", a, b))
            return a + b

        def spy_multiply(a: example.Number, b: example.Number) -> example.Number:
            invocations.append(("multiply", a, b))
            return a * b

        dispatcher = example.LocalToolDispatcher(
            allowlist={"add": spy_add, "multiply": spy_multiply}
        )

        failing_calls = [
            '{"tool": "divide", "arguments": {"a": 6, "b": 2}}',
            '{"tool": "add", "arguments": {"a": "2", "b": 3}}',
            '{"tool": "multiply", "arguments": {"a": true, "b": 3}}',
            '{"tool": "add", "arguments": {"a": 2}}',
            '{"tool": "add", "arguments": {"a": 2, "b":',
            '{"tool": "ADD", "arguments": {"a": 2, "b": 3}}',
        ]

        for raw_json in failing_calls:
            resp = dispatcher.dispatch_json(raw_json)
            self.assertFalse(resp["ok"])
            self.assertEqual(invocations, [])
            self.assertEqual(dispatcher.execution_log, [])

        # Interleaving valid and invalid calls executes only the valid targets.
        resp_add = dispatcher.dispatch_json(
            '{"tool": "add", "arguments": {"a": 2, "b": 3}}'
        )
        resp_bad = dispatcher.dispatch_json(
            '{"tool": "add", "arguments": {"a": "2", "b": 3}}'
        )
        resp_unknown = dispatcher.dispatch_json(
            '{"tool": "subtract", "arguments": {"a": 5, "b": 2}}'
        )
        resp_mul = dispatcher.dispatch_json(
            '{"tool": "multiply", "arguments": {"a": 2, "b": 3}}'
        )

        self.assertTrue(resp_add["ok"])
        self.assertEqual(resp_add["result"], 5)
        self.assertFalse(resp_bad["ok"])
        self.assertFalse(resp_unknown["ok"])
        self.assertTrue(resp_mul["ok"])
        self.assertEqual(resp_mul["result"], 6)
        self.assertEqual(invocations, [("add", 2, 3), ("multiply", 2, 3)])

    def test_builtin_fixture_suite_covers_all_categories(self) -> None:
        report = example.run_fixture_suite()
        self.assertTrue(report["all_passed"])
        self.assertGreaterEqual(report["total_cases"], 10)
        categories = {case["category"] for case in report["cases"]}
        self.assertEqual(categories, {"valid", "boundary", "invalid"})

    def test_cli_exit_codes_for_valid_and_invalid_calls(self) -> None:
        buf_ok = io.StringIO()
        with redirect_stdout(buf_ok):
            rc_ok = example.main(
                ["--call", '{"tool": "add", "arguments": {"a": 2, "b": 3}}']
            )
        self.assertEqual(rc_ok, 0)
        parsed_ok = json.loads(buf_ok.getvalue())
        self.assertTrue(parsed_ok["ok"])
        self.assertEqual(parsed_ok["result"], 5)

        buf_err = io.StringIO()
        with redirect_stdout(buf_err):
            rc_err = example.main(
                ["--call", '{"tool": "add", "arguments": {"a": "2", "b": 3}}']
            )
        self.assertEqual(rc_err, 1)
        parsed_err = json.loads(buf_err.getvalue())
        self.assertFalse(parsed_err["ok"])
        self.assertEqual(parsed_err["error"]["code"], example.ERROR_INVALID_ARGUMENTS)


if __name__ == "__main__":
    unittest.main()
