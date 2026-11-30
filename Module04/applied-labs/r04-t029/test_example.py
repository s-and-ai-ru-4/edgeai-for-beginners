import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from example import DEFAULT_MANIFEST, mock_backend, run_request


SCRIPT = Path(__file__).with_name("example.py")
FIXTURE_DIR = DEFAULT_MANIFEST.parent


class ManifestValidationTests(unittest.TestCase):
    def invoke_cli(self, context, manifest=DEFAULT_MANIFEST):
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--manifest",
                str(manifest),
                "--context",
                str(context),
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_normal_request_is_accepted_by_mock_backend(self):
        completed = self.invoke_cli(1024)

        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual(
            {
                "mode": "mock validation; no llama.cpp process or model inference",
                "status": "accepted",
                "format": "GGUF",
                "model_file": "tiny-model.gguf",
                "requested_context": 1024,
                "max_context": 2048,
            },
            json.loads(completed.stdout),
        )

    def test_context_limit_boundary_is_accepted(self):
        result = run_request(DEFAULT_MANIFEST, 2048, mock_backend)

        self.assertEqual("accepted", result["status"])
        self.assertEqual(2048, result["requested_context"])
        self.assertEqual(2048, result["max_context"])

    def test_request_over_context_limit_is_rejected(self):
        with self.assertRaisesRegex(
            ValueError, "requested context 4096 exceeds manifest max_context 2048"
        ):
            run_request(DEFAULT_MANIFEST, 4096, mock_backend)

    def test_context_limit_and_request_must_be_positive_integers(self):
        cases = [
            (
                {"format": "GGUF", "model_path": "tiny-model.gguf", "max_context": 0},
                1024,
                "max_context must be a positive integer",
            ),
            (
                {
                    "format": "GGUF",
                    "model_path": "tiny-model.gguf",
                    "max_context": 2048,
                },
                0,
                "requested context must be a positive integer",
            ),
        ]
        calls = []
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            (directory / "tiny-model.gguf").write_text("fixture", encoding="utf-8")
            manifest_path = directory / "manifest.json"
            for manifest, requested_context, error in cases:
                manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
                with self.subTest(error=error):
                    with self.assertRaisesRegex(ValueError, error):
                        run_request(manifest_path, requested_context, calls.append)
        self.assertEqual([], calls)

    def test_missing_local_file_fails_without_calling_backend(self):
        manifest = {
            "format": "GGUF",
            "model_path": "missing-model.gguf",
            "max_context": 2048,
        }
        calls = []
        with tempfile.TemporaryDirectory() as temporary_directory:
            missing_path_manifest = Path(temporary_directory) / "manifest.json"
            missing_path_manifest.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(
                ValueError, "local model file does not exist"
            ):
                run_request(missing_path_manifest, 1024, calls.append)
        self.assertEqual([], calls)

    def test_unsupported_format_is_rejected_before_backend(self):
        manifest = {
            "format": "ONNX",
            "model_path": "tiny-model.gguf",
            "max_context": 2048,
        }
        calls = []
        with tempfile.TemporaryDirectory() as temporary_directory:
            manifest_path = Path(temporary_directory) / "manifest.json"
            model_path = Path(temporary_directory) / "tiny-model.gguf"
            model_path.write_text("fixture", encoding="utf-8")
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "format must be 'GGUF'"):
                run_request(manifest_path, 1024, calls.append)
        self.assertEqual([], calls)

    def test_cli_reports_missing_local_file_with_nonzero_exit(self):
        completed = self.invoke_cli(
            1024, FIXTURE_DIR / "missing-model-manifest.json"
        )

        self.assertNotEqual(0, completed.returncode)
        self.assertIn("local model file does not exist", completed.stderr)
        self.assertEqual("", completed.stdout)

    def test_deliberately_wrong_result_comparison_fails(self):
        correct_result = run_request(DEFAULT_MANIFEST, 1024, mock_backend)
        wrong_result = copy.deepcopy(correct_result)
        wrong_result["status"] = "rejected"

        with self.assertRaises(AssertionError):
            self.assertEqual(correct_result["status"], wrong_result["status"])


if __name__ == "__main__":
    unittest.main()
