import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

from example import (
    DEFAULT_MANIFEST,
    DEFAULT_FREEZE_PREFIXES,
    assert_result_consistent,
    count_parameters,
)


SCRIPT = Path(__file__).with_name("example.py")
VALID_MANIFEST_JSON = (
    '[{"name":"encoder.weight","numel":100},'
    '{"name":"head.weight","numel":20}]'
)


class ParameterCountTests(unittest.TestCase):
    def test_default_fixture_counts_encoder_as_frozen(self):
        result = count_parameters(DEFAULT_MANIFEST, DEFAULT_FREEZE_PREFIXES)

        self.assertEqual(120, result["total_parameters"])
        self.assertEqual(20, result["trainable_parameters"])
        self.assertEqual(100, result["frozen_parameters"])
        self.assertEqual(["encoder."], result["matched_freeze_prefixes"])
        self.assertEqual([], result["unmatched_freeze_prefixes"])
        assert_result_consistent(result)

    def test_unmatched_freeze_prefix_is_reported(self):
        result = count_parameters(
            DEFAULT_MANIFEST, ("encoder.", "decoder.")
        )

        self.assertEqual(20, result["trainable_parameters"])
        self.assertEqual(["encoder."], result["matched_freeze_prefixes"])
        self.assertEqual(["decoder."], result["unmatched_freeze_prefixes"])
        assert_result_consistent(result)

    def test_prefix_equal_to_parameter_name_matches_boundary(self):
        result = count_parameters(DEFAULT_MANIFEST, ("encoder.weight",))

        self.assertEqual(20, result["trainable_parameters"])
        self.assertEqual(["encoder.weight"], result["matched_freeze_prefixes"])
        assert_result_consistent(result)

    def test_missing_numel_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "missing required field 'numel'"):
            count_parameters([{"name": "encoder.weight"}], ("encoder.",))

    def test_invalid_manifest_fails_and_next_valid_cli_input_recovers(self):
        invalid = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--manifest-json",
                '[{"name":"encoder.weight"}]',
                "--freeze-prefix",
                "encoder.",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(0, invalid.returncode)
        self.assertIn("missing required field 'numel'", invalid.stderr)

        recovered = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--manifest-json",
                VALID_MANIFEST_JSON,
                "--freeze-prefix",
                "encoder.",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(0, recovered.returncode, recovered.stderr)
        recovered_result = json.loads(recovered.stdout)
        self.assertEqual(120, recovered_result["total_parameters"])
        self.assertEqual(20, recovered_result["trainable_parameters"])
        assert_result_consistent(recovered_result)

    def test_deliberately_wrong_result_is_rejected(self):
        wrong_result = copy.deepcopy(
            count_parameters(DEFAULT_MANIFEST, DEFAULT_FREEZE_PREFIXES)
        )
        wrong_result["trainable_parameters"] = 120

        with self.assertRaisesRegex(AssertionError, "inconsistent"):
            assert_result_consistent(wrong_result)

    def test_cli_prints_default_fixture_as_json(self):
        completed = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual(
            20, json.loads(completed.stdout)["trainable_parameters"]
        )


if __name__ == "__main__":
    unittest.main()
