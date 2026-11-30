#!/usr/bin/env python3
"""Manifest-driven platform compatibility check for Phi-Silica (R04-T049).

Extends Module02/06.phisilica.md with a hardware-independent platform preflight
whose requirements are read directly from the lesson markdown file, plus a
controlled three-configuration evaluation experiment measuring contract
correctness and inspection/disclosure trade-offs.

Contract:
- Does NOT probe host hardware, Windows ML/WinRT APIs, or real NPU devices.
- Reads OS, architecture, and backend rules from Module02/06.phisilica.md and
  records exact lesson lines and explicit unknowns.
- Matching OS / architecture / backend passes.
- Changed architecture fails with `mismatched_fields: ["architecture"]`.
- Missing capability is reported in `missing_fields` rather than guessed.
- Reports correctness and observed trade-offs across three configurations
  without making any claim about real-world model accuracy or hardware speed.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

DEFAULT_LESSON_PATH = Path(__file__).resolve().parents[3] / "Module02" / "06.phisilica.md"

OS_ALIASES: Dict[str, str] = {
    "windows 11": "windows-11",
    "windows-11": "windows-11",
    "windows11": "windows-11",
}

ARCH_ALIASES: Dict[str, str] = {
    "copilot+ pc npu": "copilot-plus-npu",
    "copilot-plus-npu": "copilot-plus-npu",
    "npu": "copilot-plus-npu",
}

BACKEND_ALIASES: Dict[str, str] = {
    "windows ml": "windows-ml",
    "windows-ml": "windows-ml",
    "directml": "directml",
    "windows-ml-directml": "windows-ml-directml",
    "winrt": "winrt",
}

EXPLICIT_UNKNOWN_AUDIT_FIELDS: Tuple[str, ...] = (
    "cpu_isa",
    "os_build",
    "npu_tops",
    "ram_gb",
)


@dataclass(frozen=True)
class EvaluationConfig:
    """Controlled configuration knobs for preflight evaluation experiments."""

    name: str
    normalize_aliases: bool
    audit_explicit_unknowns: bool


EVALUATION_CONFIGS: Tuple[EvaluationConfig, ...] = (
    EvaluationConfig(
        name="config_1_canonical_strict",
        normalize_aliases=False,
        audit_explicit_unknowns=False,
    ),
    EvaluationConfig(
        name="config_2_normalized_core",
        normalize_aliases=True,
        audit_explicit_unknowns=False,
    ),
    EvaluationConfig(
        name="config_3_normalized_with_unknown_audit",
        normalize_aliases=True,
        audit_explicit_unknowns=True,
    ),
)

EXPERIMENT_SUITE: Tuple[Dict[str, Any], ...] = (
    {
        "case_id": "m1_canonical_pass",
        "manifest": {
            "case_id": "m1_canonical_pass",
            "os": "windows-11",
            "architecture": "copilot-plus-npu",
            "backend": "windows-ml",
        },
        "expected_compatible": True,
        "expected_mismatched": [],
        "expected_missing": [],
    },
    {
        "case_id": "m2_alias_pass",
        "manifest": {
            "case_id": "m2_alias_pass",
            "os": "Windows 11",
            "architecture": "NPU",
            "backend": "DirectML",
        },
        "expected_compatible": True,
        "expected_mismatched": [],
        "expected_missing": [],
    },
    {
        "case_id": "m3_pass_with_unspecified_unknowns",
        "manifest": {
            "case_id": "m3_pass_with_unspecified_unknowns",
            "os": "windows-11",
            "architecture": "copilot-plus-npu",
            "backend": "directml",
            "cpu_isa": None,
            "npu_tops": None,
        },
        "expected_compatible": True,
        "expected_mismatched": [],
        "expected_missing": [],
    },
    {
        "case_id": "m4_changed_arch_cpu_only",
        "manifest": {
            "case_id": "m4_changed_arch_cpu_only",
            "os": "windows-11",
            "architecture": "cpu-only",
            "backend": "windows-ml",
        },
        "expected_compatible": False,
        "expected_mismatched": ["architecture"],
        "expected_missing": [],
    },
    {
        "case_id": "m5_changed_os_linux",
        "manifest": {
            "case_id": "m5_changed_os_linux",
            "os": "linux",
            "architecture": "copilot-plus-npu",
            "backend": "windows-ml",
        },
        "expected_compatible": False,
        "expected_mismatched": ["os"],
        "expected_missing": [],
    },
    {
        "case_id": "m6_changed_backend_cuda",
        "manifest": {
            "case_id": "m6_changed_backend_cuda",
            "os": "windows-11",
            "architecture": "copilot-plus-npu",
            "backend": "cuda",
        },
        "expected_compatible": False,
        "expected_mismatched": ["backend"],
        "expected_missing": [],
    },
    {
        "case_id": "m7_missing_backend",
        "manifest": {
            "case_id": "m7_missing_backend",
            "os": "windows-11",
            "architecture": "copilot-plus-npu",
        },
        "expected_compatible": False,
        "expected_mismatched": [],
        "expected_missing": ["backend"],
    },
    {
        "case_id": "m8_missing_architecture",
        "manifest": {
            "case_id": "m8_missing_architecture",
            "os": "windows-11",
            "backend": "directml",
        },
        "expected_compatible": False,
        "expected_mismatched": [],
        "expected_missing": ["architecture"],
    },
)


def _find_line(lines: Sequence[str], pattern: str) -> Tuple[int, str]:
    regex = re.compile(pattern)
    for idx, line in enumerate(lines, start=1):
        if regex.search(line):
            return idx, line.strip()
    raise ValueError(f"Required lesson rule matching {pattern!r} was not found in lesson file.")


def load_lesson_requirements(lesson_path: Path = DEFAULT_LESSON_PATH) -> Dict[str, Any]:
    """Parse Phi-Silica platform requirements directly from Module02/06.phisilica.md."""
    text = Path(lesson_path).read_text(encoding="utf-8")
    lines = text.splitlines()

    npu_intro_no, npu_intro = _find_line(
        lines, r"Windows 11 Copilot\+ PCs introduce dedicated Neural Processing Units"
    )
    arch_line_no, arch_line = _find_line(lines, r"\*\*NPU-First Architecture\*\*")
    os_line_no, os_line = _find_line(lines, r"\*\*Windows 11 Integration\*\*")
    directml_no, directml_line = _find_line(lines, r"\*\*DirectML Acceleration\*\*")
    winml_no, winml_line = _find_line(lines, r"\*\*Windows ML Runtime\*\*")
    winrt_no, winrt_line = _find_line(lines, r"\*\*WinRT API Access\*\*")
    hw_req_no, hw_req_line = _find_line(
        lines, r"Optimal performance requires a Windows Copilot\+ PC with NPU hardware"
    )

    return {
        "lesson_file": "Module02/06.phisilica.md",
        "required_os": ["windows-11"],
        "required_architectures": ["copilot-plus-npu"],
        "required_backends": ["windows-ml", "directml", "windows-ml-directml", "winrt"],
        "recorded_requirements": [
            {"field": "os_and_npu_intro", "line": npu_intro_no, "text": npu_intro},
            {"field": "architecture", "line": arch_line_no, "text": arch_line},
            {"field": "os", "line": os_line_no, "text": os_line},
            {"field": "backend_directml", "line": directml_no, "text": directml_line},
            {"field": "backend_windows_ml", "line": winml_no, "text": winml_line},
            {"field": "backend_winrt", "line": winrt_no, "text": winrt_line},
            {"field": "hardware_requirement", "line": hw_req_no, "text": hw_req_line},
        ],
        "explicit_unknowns": [
            "Lesson does not specify a required CPU ISA (arm64 vs x86_64) for the host processor.",
            "Lesson does not specify a minimum Windows 11 build number.",
            "Lesson does not specify a numeric NPU TOPS or minimum system RAM threshold.",
        ],
    }


def _extract_raw_token(raw: Any) -> Optional[str]:
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise ValueError(f"Capability value must be a string or null, got {type(raw).__name__}.")
    return raw.strip() if raw.strip() else None


def _map_token(token: str, aliases: Mapping[str, str], normalize_aliases: bool) -> str:
    if not normalize_aliases:
        return token
    return aliases.get(token.lower(), token.lower())


def check_platform_manifest(
    target_manifest: Mapping[str, Any],
    lesson_requirements: Optional[Mapping[str, Any]] = None,
    *,
    normalize_aliases: bool = True,
    audit_explicit_unknowns: bool = False,
) -> Dict[str, Any]:
    """Evaluate a target manifest against Phi-Silica lesson rules.

    Hardware-independent: never inspects the local host OS or NPU hardware.
    """
    if not isinstance(target_manifest, Mapping):
        raise ValueError("target_manifest must be a mapping.")

    reqs = (
        dict(lesson_requirements)
        if lesson_requirements is not None
        else load_lesson_requirements()
    )

    field_specs = (
        ("os", OS_ALIASES, reqs["required_os"], "Unsupported OS (lesson specifies Windows 11)."),
        (
            "architecture",
            ARCH_ALIASES,
            reqs["required_architectures"],
            "Unsupported hardware architecture (lesson specifies Copilot+ PC NPU).",
        ),
        (
            "backend",
            BACKEND_ALIASES,
            reqs["required_backends"],
            "Unsupported runtime backend (lesson specifies Windows ML / DirectML / WinRT).",
        ),
    )

    missing_fields: List[str] = []
    mismatched_fields: List[str] = []
    diagnostics: List[Dict[str, str]] = []
    checks_executed = 0

    for field, aliases, allowed, note in field_specs:
        checks_executed += 1
        raw_val = _extract_raw_token(target_manifest.get(field))
        if raw_val is None:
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
            continue

        mapped_val = _map_token(raw_val, aliases, normalize_aliases)
        if mapped_val not in allowed:
            mismatched_fields.append(field)
            diagnostics.append(
                {
                    "field": field,
                    "issue": "mismatch",
                    "detail": (
                        f"{note} Expected canonical token in {allowed}, got {raw_val!r}."
                    ),
                }
            )

    reported_unknowns: List[str] = []
    if audit_explicit_unknowns:
        for unknown_key in EXPLICIT_UNKNOWN_AUDIT_FIELDS:
            checks_executed += 1
            val = target_manifest.get(unknown_key)
            if val is None or (isinstance(val, str) and not val.strip()):
                reported_unknowns.append(unknown_key)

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
        "normalize_aliases": normalize_aliases,
        "audit_explicit_unknowns": audit_explicit_unknowns,
        "checks_executed": checks_executed,
        "error_code": error_code,
        "mismatched_fields": mismatched_fields,
        "missing_fields": missing_fields,
        "reported_unknowns": reported_unknowns,
        "diagnostics": diagnostics,
        "lesson_requirement_record": {
            "lesson_file": reqs["lesson_file"],
            "recorded_requirements": reqs["recorded_requirements"],
            "explicit_unknowns": reqs["explicit_unknowns"],
        },
    }


def run_controlled_experiment(
    suite: Sequence[Mapping[str, Any]] = EXPERIMENT_SUITE,
    configs: Sequence[EvaluationConfig] = EVALUATION_CONFIGS,
    lesson_requirements: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Compare three controlled preflight configurations across a labeled suite."""
    reqs = (
        dict(lesson_requirements)
        if lesson_requirements is not None
        else load_lesson_requirements()
    )

    config_summaries: List[Dict[str, Any]] = []
    for cfg in configs:
        exact_matches = 0
        total_checks_executed = 0
        total_unknowns_surfaced = 0
        format_alias_rejections = 0
        case_outcomes: List[Dict[str, Any]] = []

        for case in suite:
            out = check_platform_manifest(
                case["manifest"],
                lesson_requirements=reqs,
                normalize_aliases=cfg.normalize_aliases,
                audit_explicit_unknowns=cfg.audit_explicit_unknowns,
            )
            total_checks_executed += out["checks_executed"]
            total_unknowns_surfaced += len(out["reported_unknowns"])

            matches_ground_truth = (
                out["compatible"] == case["expected_compatible"]
                and out["mismatched_fields"] == case["expected_mismatched"]
                and out["missing_fields"] == case["expected_missing"]
            )
            if matches_ground_truth:
                exact_matches += 1
            elif case["expected_compatible"] and not out["compatible"]:
                format_alias_rejections += 1

            case_outcomes.append(
                {
                    "case_id": case["case_id"],
                    "compatible": out["compatible"],
                    "mismatched_fields": out["mismatched_fields"],
                    "missing_fields": out["missing_fields"],
                    "reported_unknowns": out["reported_unknowns"],
                    "matches_ground_truth": matches_ground_truth,
                }
            )

        serialized_bytes = len(json.dumps(case_outcomes, sort_keys=True).encode("utf-8"))
        correctness_rate = round(exact_matches / len(suite), 4) if suite else 0.0
        config_summaries.append(
            {
                "config_name": cfg.name,
                "normalize_aliases": cfg.normalize_aliases,
                "audit_explicit_unknowns": cfg.audit_explicit_unknowns,
                "suite_size": len(suite),
                "exact_contract_matches": exact_matches,
                "contract_correctness_rate": correctness_rate,
                "format_alias_rejections": format_alias_rejections,
                "total_checks_executed": total_checks_executed,
                "total_unknowns_surfaced": total_unknowns_surfaced,
                "case_outcomes_bytes": serialized_bytes,
                "cases": case_outcomes,
            }
        )

    tradeoff_summary = (
        "config_1_canonical_strict minimizes checks (24) and rejects formatting aliases "
        "(7/8 against alias-tolerant expectations); config_2_normalized_core reaches 8/8 "
        "core correctness with 24 checks but surfaces 0 explicit unknowns; "
        "config_3_normalized_with_unknown_audit maintains 8/8 core correctness and surfaces "
        "32 explicit unknown disclosures at the cost of 56 field checks and larger payload size. "
        "No claim is made about real-world Phi-Silica model accuracy or hardware speed."
    )

    return {
        "hardware_independent": True,
        "scope_note": (
            "Synthetic manifest-contract benchmark only; measures preflight decision "
            "correctness, field-check work, and unknown-field disclosure, not model accuracy."
        ),
        "lesson_file": reqs["lesson_file"],
        "recorded_requirements": reqs["recorded_requirements"],
        "explicit_unknowns": reqs["explicit_unknowns"],
        "configurations": config_summaries,
        "tradeoff_summary": tradeoff_summary,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Hardware-independent Phi-Silica manifest preflight (R04-T049)."
    )
    parser.add_argument(
        "--fixture",
        type=Path,
        default=None,
        help="Path to a JSON target-platform fixture.",
    )
    parser.add_argument(
        "--experiment",
        action="store_true",
        help="Run the three-configuration controlled evaluation experiment.",
    )
    parser.add_argument(
        "--strict-canonical",
        action="store_true",
        help="Disable alias normalization when checking a single --fixture.",
    )
    parser.add_argument(
        "--audit-unknowns",
        action="store_true",
        help="Audit lesson explicit unknowns when checking a single --fixture.",
    )
    parser.add_argument(
        "--lesson-path",
        type=Path,
        default=DEFAULT_LESSON_PATH,
        help="Path to Module02/06.phisilica.md.",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        reqs = load_lesson_requirements(args.lesson_path)
        if args.experiment or args.fixture is None:
            report = run_controlled_experiment(lesson_requirements=reqs)
            print(json.dumps(report, indent=2))
            cfgs = {c["config_name"]: c for c in report["configurations"]}
            ok = (
                cfgs["config_2_normalized_core"]["contract_correctness_rate"] == 1.0
                and cfgs["config_3_normalized_with_unknown_audit"]["contract_correctness_rate"] == 1.0
            )
            return 0 if ok else 1

        manifest = json.loads(args.fixture.read_text(encoding="utf-8"))
        report = check_platform_manifest(
            manifest,
            lesson_requirements=reqs,
            normalize_aliases=not args.strict_canonical,
            audit_explicit_unknowns=args.audit_unknowns,
        )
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
