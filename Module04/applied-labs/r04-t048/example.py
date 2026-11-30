#!/usr/bin/env python3
"""Manifest-driven platform compatibility check for Qualcomm QNN (R04-T048).

Extends Module04/07.QualcommQNN.md with a hardware-independent platform preflight
whose requirements are read directly from the lesson markdown file, plus a
three-question scenario assessment (predict output, diagnose failure, choose
boundary policy) with rationales and executable checks.

Contract:
- Does NOT probe host hardware, inspect `ctypes.CDLL`, or invoke QNN SDK tools.
- Reads OS, architecture, and backend rules from Module04/07.QualcommQNN.md and
  records exact lesson lines and explicit unknowns in every result.
- Matching OS / architecture / backend passes.
- Changed architecture fails with `mismatched_fields: ["architecture"]`.
- Missing capability is reported in `missing_fields` rather than guessed.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

DEFAULT_LESSON_PATH = Path(__file__).resolve().parents[3] / "Module04" / "07.QualcommQNN.md"


def _find_line(lines: Sequence[str], pattern: str) -> Tuple[int, str]:
    regex = re.compile(pattern)
    for idx, line in enumerate(lines, start=1):
        if regex.search(line):
            return idx, line.strip()
    raise ValueError(f"Required lesson rule matching {pattern!r} was not found in lesson file.")


def load_lesson_requirements(lesson_path: Path = DEFAULT_LESSON_PATH) -> Dict[str, Any]:
    """Parse Qualcomm QNN platform requirements directly from Module04/07.QualcommQNN.md."""
    text = Path(lesson_path).read_text(encoding="utf-8")
    lines = text.splitlines()

    sdk_line_no, sdk_line = _find_line(lines, r"Qualcomm QNN SDK")
    hw_line_no, hw_line = _find_line(lines, r"Compatible Qualcomm hardware or simulator")
    ndk_line_no, ndk_line = _find_line(lines, r"Android NDK \(for mobile deployment\)")
    os_line_no, os_line = _find_line(lines, r"Linux or Windows development environment")
    x86_line_no, x86_line = _find_line(lines, r"-t\s+x86_64-linux-clang")
    arm64_line_no, arm64_line = _find_line(lines, r"-t\s+aarch64-android")
    backends_line_no, backends_line = _find_line(lines, r"--target_backends\s+htp,gpu,cpu")

    backends_match = re.search(r"--target_backends\s+([a-z0-9_,]+)", backends_line)
    if not backends_match:
        raise ValueError(f"Could not parse target backends from line {backends_line_no}: {backends_line}")
    parsed_backends = [item.strip().lower() for item in backends_match.group(1).split(",") if item.strip()]

    return {
        "lesson_file": "Module04/07.QualcommQNN.md",
        "supported_os": ["linux", "windows"],
        "supported_architectures": ["x86_64", "aarch64"],
        "supported_backends": parsed_backends,
        "recorded_requirements": [
            {"field": "sdk", "line": sdk_line_no, "text": sdk_line},
            {"field": "hardware_or_sim", "line": hw_line_no, "text": hw_line},
            {"field": "mobile_ndk", "line": ndk_line_no, "text": ndk_line},
            {"field": "os", "line": os_line_no, "text": os_line},
            {"field": "arch_host_target", "line": x86_line_no, "text": x86_line},
            {"field": "arch_mobile_target", "line": arm64_line_no, "text": arm64_line},
            {"field": "backends", "line": backends_line_no, "text": backends_line},
        ],
        "explicit_unknowns": [
            "Specific Linux distribution, kernel version, and Windows build number are not stated in Prerequisites.",
            "Exact QNN SDK version and Qualcomm Snapdragon SoC model are not specified.",
            "Whether execution targets physical Qualcomm hardware or the QNN simulator is left open.",
        ],
    }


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
    """Evaluate a target environment manifest against lesson-derived QNN rules.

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
                        "reported explicitly rather than guessed."
                    ),
                }
            )

    checks = (
        ("os", reqs["supported_os"], "Unsupported development OS (lesson specifies Linux or Windows)."),
        (
            "architecture",
            reqs["supported_architectures"],
            "Unsupported target architecture (lesson targets x86_64 or aarch64).",
        ),
        (
            "backend",
            reqs["supported_backends"],
            "Unsupported QNN backend (lesson specifies htp, gpu, or cpu).",
        ),
    )

    for field, allowed_values, note in checks:
        val = normalized[field]
        if val is not None and val not in allowed_values:
            mismatched_fields.append(field)
            diagnostics.append(
                {
                    "field": field,
                    "issue": "mismatch",
                    "detail": (
                        f"{note} Expected one of {allowed_values}, got '{target_manifest.get(field)}'."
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


def run_scenario_assessment(
    lesson_requirements: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Evaluate three applied scenario questions with rationales and executable checks."""
    reqs = (
        dict(lesson_requirements)
        if lesson_requirements is not None
        else load_lesson_requirements()
    )

    # Q1: Predict an output
    q1_input = {
        "case_id": "q1_predict_valid_linux_x86_64_htp",
        "os": "linux",
        "architecture": "x86_64",
        "backend": "htp",
    }
    q1_actual = check_platform_manifest(q1_input, lesson_requirements=reqs)
    q1_expected = {
        "status": "pass",
        "compatible": True,
        "mismatched_fields": [],
        "missing_fields": [],
        "error_code": None,
    }
    q1_passed = all(q1_actual[k] == v for k, v in q1_expected.items())

    # Q2: Diagnose a failure
    q2_input = {
        "case_id": "q2_diagnose_changed_arch_armv7l",
        "os": "linux",
        "architecture": "armv7l",
        "backend": "htp",
    }
    q2_actual = check_platform_manifest(q2_input, lesson_requirements=reqs)
    q2_expected = {
        "status": "fail",
        "compatible": False,
        "error_code": "PLATFORM_MISMATCH",
        "mismatched_fields": ["architecture"],
        "missing_fields": [],
    }
    q2_passed = all(q2_actual[k] == v for k, v in q2_expected.items())

    # Q3: Choose a boundary policy
    q3_input = {
        "case_id": "q3_policy_missing_backend",
        "os": "linux",
        "architecture": "x86_64",
    }
    q3_actual = check_platform_manifest(q3_input, lesson_requirements=reqs)
    q3_expected = {
        "status": "fail",
        "compatible": False,
        "error_code": "MISSING_CAPABILITY",
        "missing_fields": ["backend"],
        "mismatched_fields": [],
        "guessed_missing_capabilities": False,
    }
    q3_passed = all(q3_actual[k] == v for k, v in q3_expected.items())

    questions = [
        {
            "id": "Q1",
            "category": "predict_output",
            "question": (
                "Predict the preflight status, mismatched_fields, and missing_fields for "
                "manifest {os='linux', architecture='x86_64', backend='htp'}."
            ),
            "answer": q1_expected,
            "rationale": (
                "Module04/07.QualcommQNN.md documents Linux/Windows as supported development OSes "
                "(line 46), x86_64 via '-t x86_64-linux-clang' (line 162), and 'htp' via "
                "'--target_backends htp,gpu,cpu' (line 236). All three fields match, so the check passes."
            ),
            "input_fixture": q1_input,
            "check_passed": q1_passed,
            "observed": {k: q1_actual[k] for k in q1_expected},
        },
        {
            "id": "Q2",
            "category": "diagnose_failure",
            "question": (
                "Diagnose the failure for manifest {os='linux', architecture='armv7l', backend='htp'} "
                "and identify which field fails."
            ),
            "answer": q2_expected,
            "rationale": (
                "Linux and the HTP backend match the lesson, but 'armv7l' (32-bit ARM) is not "
                "one of the lesson-documented targets ('x86_64' or 'aarch64'). The checker fails "
                "with PLATFORM_MISMATCH and isolates ['architecture'] in mismatched_fields."
            ),
            "input_fixture": q2_input,
            "check_passed": q2_passed,
            "observed": {k: q2_actual[k] for k in q2_expected},
        },
        {
            "id": "Q3",
            "category": "choose_boundary_policy",
            "question": (
                "When {os='linux', architecture='x86_64'} omits 'backend', should the checker "
                "(A) guess 'cpu' as a silent fallback or (B) fail-closed and report missing 'backend'?"
            ),
            "answer": {
                "chosen_policy": "B_fail_closed_report_missing",
                **q3_expected,
            },
            "rationale": (
                "Policy B is required: Module04/07.QualcommQNN.md assigns distinct precision modes, "
                "operator sets, and runtime shared libraries (libQnnHtp.so vs libQnnGpu.so) to "
                "each backend, so guessing 'cpu' could mask incompatible precision/runtime assumptions."
            ),
            "input_fixture": q3_input,
            "check_passed": q3_passed,
            "observed": {k: q3_actual[k] for k in q3_expected},
        },
    ]

    return {
        "hardware_independent": True,
        "lesson_file": reqs["lesson_file"],
        "recorded_requirements": reqs["recorded_requirements"],
        "explicit_unknowns": reqs["explicit_unknowns"],
        "all_checks_passed": all(item["check_passed"] for item in questions),
        "questions": questions,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Hardware-independent Qualcomm QNN manifest preflight (R04-T048)."
    )
    parser.add_argument(
        "--fixture",
        type=Path,
        default=None,
        help="Path to a JSON target-platform fixture.",
    )
    parser.add_argument(
        "--assess",
        action="store_true",
        help="Run the three-question scenario assessment and executable checks.",
    )
    parser.add_argument(
        "--lesson-path",
        type=Path,
        default=DEFAULT_LESSON_PATH,
        help="Path to Module04/07.QualcommQNN.md.",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        reqs = load_lesson_requirements(args.lesson_path)
        if args.assess or args.fixture is None:
            report = run_scenario_assessment(lesson_requirements=reqs)
            print(json.dumps(report, indent=2))
            return 0 if report["all_checks_passed"] else 1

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
