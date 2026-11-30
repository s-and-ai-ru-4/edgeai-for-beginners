#!/usr/bin/env python3
"""Manifest-driven platform compatibility check for Apple MLX (R04-T047).

Extends Module04/05.AppleMLX.md with a hardware-independent platform preflight
whose requirements are read directly from the lesson markdown file.

Contract:
- Does NOT probe host hardware (`platform.system()`, `platform.machine()`, etc.).
- Reads required OS, architecture, and backend rules from Module04/05.AppleMLX.md
  and records the exact lesson lines used.
- Matching OS / architecture / backend fixture passes.
- Changed architecture (e.g., `i386` under Rosetta or `x86_64`) fails and
  reports `mismatched_fields: ["architecture"]`.
- Missing capability (e.g., absent/null `backend` or `architecture`) is reported
  explicitly in `missing_fields` rather than guessed.
- Demonstrates failure and recovery across sequential inputs without poisoned state.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

DEFAULT_LESSON_PATH = Path(__file__).resolve().parents[3] / "Module04" / "05.AppleMLX.md"

DEFAULT_FAILURE_RECOVERY_SEQUENCE: Tuple[Dict[str, Any], ...] = (
    {
        "case_id": "step_1_missing_backend",
        "os": "macOS",
        "os_version": "14.5",
        "architecture": "arm64",
    },
    {
        "case_id": "step_2_rosetta_architecture",
        "os": "macOS",
        "os_version": "14.5",
        "architecture": "i386",
        "backend": "mlx",
    },
    {
        "case_id": "step_3_recovered_valid_apple_silicon",
        "os": "macOS",
        "os_version": "14.5",
        "architecture": "arm64",
        "backend": "mlx",
    },
)


def _find_line(lines: Sequence[str], pattern: str) -> Tuple[int, str]:
    regex = re.compile(pattern)
    for idx, line in enumerate(lines, start=1):
        if regex.search(line):
            return idx, line.strip()
    raise ValueError(f"Required lesson rule matching {pattern!r} was not found in lesson file.")


def load_lesson_requirements(lesson_path: Path = DEFAULT_LESSON_PATH) -> Dict[str, Any]:
    """Parse Apple MLX platform requirements directly from Module04/05.AppleMLX.md."""
    text = Path(lesson_path).read_text(encoding="utf-8")
    lines = text.splitlines()

    os_line_no, os_line = _find_line(lines, r"\*\*macOS\s+13\.0\+\*\*")
    silicon_line_no, silicon_line = _find_line(lines, r"\*\*Apple Silicon\*\*")
    native_arm_line_no, native_arm_line = _find_line(lines, r"\*\*Native ARM environment\*\*")
    rosetta_line_no, rosetta_line = _find_line(lines, r"Should output 'arm', not 'i386'")
    mlx_install_line_no, mlx_install_line = _find_line(lines, r"pip install mlx-lm")
    unified_mem_line_no, unified_mem_line = _find_line(
        lines, r"Apple Silicon's unified memory architecture"
    )

    version_match = re.search(r"macOS\s+(\d+)\.(\d+)\+", os_line)
    if not version_match:
        raise ValueError(f"Could not parse minimum macOS version from line {os_line_no}: {os_line}")
    min_major, min_minor = int(version_match.group(1)), int(version_match.group(2))

    return {
        "lesson_file": "Module04/05.AppleMLX.md",
        "required_os": "macos",
        "min_os_version": [min_major, min_minor],
        "required_architectures": ["arm", "arm64"],
        "disallowed_architectures_noted": ["i386", "x86_64"],
        "required_backends": ["mlx", "mlx-lm"],
        "recorded_requirements": [
            {"field": "os", "line": os_line_no, "text": os_line},
            {"field": "architecture_silicon", "line": silicon_line_no, "text": silicon_line},
            {"field": "architecture_native_arm", "line": native_arm_line_no, "text": native_arm_line},
            {"field": "architecture_probe_rule", "line": rosetta_line_no, "text": rosetta_line},
            {"field": "backend_package", "line": mlx_install_line_no, "text": mlx_install_line},
            {"field": "backend_memory", "line": unified_mem_line_no, "text": unified_mem_line},
        ],
        "explicit_unknowns": [
            "Specific Apple Silicon chip generation (M1/M2/M3/M4) is illustrative, not a hard single-chip requirement.",
            "Exact Metal GPU core count and unified memory bandwidth are not specified in System Requirements.",
            "Wired GPU memory sysctl threshold is noted only as an optional macOS 15+ memory tuning tip.",
        ],
    }


def _parse_version_tuple(raw: Any) -> Tuple[int, int]:
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        raise ValueError(f"os_version must be a dotted version string like '14.5', got {raw!r}.")
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f"os_version must be a non-empty dotted string, got {raw!r}.")
    parts = raw.strip().split(".")
    if not all(part.isdigit() for part in parts) or len(parts) < 2:
        raise ValueError(f"Invalid os_version format {raw!r}; expected major.minor (e.g. '14.5').")
    return int(parts[0]), int(parts[1])


def _normalize_token(raw: Any) -> Optional[str]:
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise ValueError(f"Capability value must be a string or null, got {type(raw).__name__}.")
    cleaned = raw.strip().lower()
    return cleaned if cleaned else None


def check_platform_manifest(
    target_manifest: Mapping[str, Any],
    lesson_requirements: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Evaluate a target environment manifest against lesson-derived MLX requirements.

    Hardware-independent: never inspects the running machine.
    """
    if not isinstance(target_manifest, Mapping):
        raise ValueError("target_manifest must be a mapping.")

    reqs = (
        dict(lesson_requirements)
        if lesson_requirements is not None
        else load_lesson_requirements()
    )

    required_fields = ("os", "architecture", "backend")
    missing_fields: List[str] = []
    mismatched_fields: List[str] = []
    diagnostics: List[Dict[str, str]] = []

    normalized: Dict[str, Optional[str]] = {}
    for field in required_fields:
        val = _normalize_token(target_manifest.get(field))
        normalized[field] = val
        if val is None:
            missing_fields.append(field)
            diagnostics.append(
                {
                    "field": field,
                    "issue": "missing_capability",
                    "detail": (
                        f"Required capability '{field}' is missing or empty; "
                        "refusing to guess or infer host capability."
                    ),
                }
            )

    if normalized["os"] is not None and normalized["os"] != reqs["required_os"]:
        mismatched_fields.append("os")
        diagnostics.append(
            {
                "field": "os",
                "issue": "mismatch",
                "detail": (
                    f"Expected OS '{reqs['required_os']}' (>= {reqs['min_os_version'][0]}."
                    f"{reqs['min_os_version'][1]}), got '{target_manifest.get('os')}'."
                ),
            }
        )

    if "os_version" in target_manifest and target_manifest["os_version"] is not None:
        parsed_ver = _parse_version_tuple(target_manifest["os_version"])
        min_ver = tuple(reqs["min_os_version"])
        if parsed_ver < min_ver:
            mismatched_fields.append("os_version")
            diagnostics.append(
                {
                    "field": "os_version",
                    "issue": "mismatch",
                    "detail": (
                        f"OS version {target_manifest['os_version']} is below required "
                        f"minimum {min_ver[0]}.{min_ver[1]}."
                    ),
                }
            )

    if normalized["architecture"] is not None:
        if normalized["architecture"] not in reqs["required_architectures"]:
            mismatched_fields.append("architecture")
            rosetta_hint = (
                " Output 'i386' indicates Rosetta/x86 Python instead of native Apple Silicon ARM."
                if normalized["architecture"] in ("i386", "x86_64")
                else ""
            )
            diagnostics.append(
                {
                    "field": "architecture",
                    "issue": "mismatch",
                    "detail": (
                        f"Expected native ARM architecture in {reqs['required_architectures']}, "
                        f"got '{target_manifest.get('architecture')}'.{rosetta_hint}"
                    ),
                }
            )

    if normalized["backend"] is not None:
        if normalized["backend"] not in reqs["required_backends"]:
            mismatched_fields.append("backend")
            diagnostics.append(
                {
                    "field": "backend",
                    "issue": "mismatch",
                    "detail": (
                        f"Expected MLX backend in {reqs['required_backends']}, "
                        f"got '{target_manifest.get('backend')}'."
                    ),
                }
            )

    compatible = not missing_fields and not mismatched_fields
    if compatible:
        error_code = None
    elif missing_fields and mismatched_fields:
        error_code = "MISSING_AND_MISMATCHED_CAPABILITY"
    elif missing_fields:
        error_code = "MISSING_CAPABILITY"
    else:
        error_code = "PLATFORM_MISMATCH"

    return {
        "case_id": target_manifest.get("case_id", "unnamed"),
        "status": "pass" if compatible else "fail",
        "compatible": compatible,
        "hardware_independent": True,
        "guessed_missing_capabilities": False,
        "error_code": error_code,
        "mismatched_fields": mismatched_fields,
        "missing_fields": missing_fields,
        "diagnostics": diagnostics,
        "lesson_requirement_record": {
            "lesson_file": reqs["lesson_file"],
            "recorded_requirements": reqs["recorded_requirements"],
            "explicit_unknowns": reqs["explicit_unknowns"],
        },
    }


def evaluate_failure_and_recovery(
    sequence: Sequence[Mapping[str, Any]] = DEFAULT_FAILURE_RECOVERY_SEQUENCE,
    lesson_requirements: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Run sequential manifests showing documented failure explanation and clean recovery."""
    reqs = (
        dict(lesson_requirements)
        if lesson_requirements is not None
        else load_lesson_requirements()
    )
    steps: List[Dict[str, Any]] = []
    saw_failure = False
    recovered_after_failure = False

    for entry in sequence:
        report = check_platform_manifest(entry, lesson_requirements=reqs)
        if not report["compatible"]:
            saw_failure = True
            note = (
                "Expected failure recorded without guessing missing fields or mutating checker state."
            )
        elif saw_failure:
            recovered_after_failure = True
            note = "Clean stateless recovery on the next valid Apple Silicon MLX manifest."
        else:
            note = "Valid Apple Silicon MLX manifest passed."

        steps.append(
            {
                "case_id": report["case_id"],
                "input": dict(entry),
                "status": report["status"],
                "compatible": report["compatible"],
                "error_code": report["error_code"],
                "mismatched_fields": report["mismatched_fields"],
                "missing_fields": report["missing_fields"],
                "diagnostics": report["diagnostics"],
                "recovery_note": note,
            }
        )

    return {
        "hardware_independent": True,
        "lesson_file": reqs["lesson_file"],
        "recorded_requirements": reqs["recorded_requirements"],
        "explicit_unknowns": reqs["explicit_unknowns"],
        "saw_documented_failure": saw_failure,
        "recovered_on_valid_input": recovered_after_failure,
        "steps": steps,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Hardware-independent Apple MLX manifest preflight (R04-T047)."
    )
    parser.add_argument(
        "--fixture",
        type=Path,
        default=None,
        help="Path to a JSON target-platform fixture.",
    )
    parser.add_argument(
        "--sequence",
        action="store_true",
        help="Run the documented invalid/missing-data failure and recovery sequence.",
    )
    parser.add_argument(
        "--lesson-path",
        type=Path,
        default=DEFAULT_LESSON_PATH,
        help="Path to Module04/05.AppleMLX.md.",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        reqs = load_lesson_requirements(args.lesson_path)
        if args.sequence or args.fixture is None:
            report = evaluate_failure_and_recovery(
                DEFAULT_FAILURE_RECOVERY_SEQUENCE, lesson_requirements=reqs
            )
            print(json.dumps(report, indent=2))
            ok = report["saw_documented_failure"] and report["recovered_on_valid_input"]
            return 0 if ok else 1

        manifest = json.loads(args.fixture.read_text(encoding="utf-8"))
        report = check_platform_manifest(manifest, lesson_requirements=reqs)
        print(json.dumps(report, indent=2))
        return 0 if report["compatible"] else 2
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(
            json.dumps(
                {
                    "status": "error",
                    "error_code": "INVALID_INPUT",
                    "message": str(exc),
                },
                indent=2,
            ),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
