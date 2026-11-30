#!/usr/bin/env python3
"""
Automated check script for Task R04-T026.
Validates trainable-parameter accounting, prefix freezing, unmatched prefix detection,
and refactoring equivalence.
Saves evidence with inputs, expected vs actual outputs, tool versions, and test logs.
Exits non-zero if any check fails.
"""

import json
import os
import platform
import subprocess
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LAB_DIR = os.path.join(REPO_ROOT, "Module05", "applied-labs", "r04-t026")
OUTPUT_DIR = os.path.abspath(os.path.dirname(__file__))

if LAB_DIR not in sys.path:
    sys.path.insert(0, LAB_DIR)

from example import (
    CANONICAL_FREEZE_PREFIXES,
    CANONICAL_MANIFEST,
    refactored_parameter_accounting,
    verify_equivalence,
)


def gather_tool_versions():
    git_ver = "unknown"
    try:
        git_res = subprocess.run(["git", "--version"], capture_output=True, text=True, check=True)
        git_ver = git_res.stdout.strip()
    except Exception:
        pass

    return {
        "python_version": sys.version,
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "git_version": git_ver,
    }


def run_checks():
    print(f"[*] Running Task R04-T026 checks from {REPO_ROOT}...")

    # Step 1: Run unittests via discover
    cmd = [
        sys.executable,
        "-m",
        "unittest",
        "discover",
        "-s",
        "Module05/applied-labs/r04-t026",
        "-p",
        "test_*.py",
        "-v",
    ]
    test_run = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
    print(test_run.stdout)
    print(test_run.stderr)

    if test_run.returncode != 0:
        print("[!] Unit tests failed with non-zero exit code!")
        sys.exit(test_run.returncode)

    # Step 2: Canonical scenario check
    res_canonical = refactored_parameter_accounting(CANONICAL_MANIFEST, CANONICAL_FREEZE_PREFIXES)
    is_equiv, base_out, ref_out = verify_equivalence(CANONICAL_MANIFEST, CANONICAL_FREEZE_PREFIXES)

    # Step 3: Unmatched prefix scenario check
    typo_prefixes = ["encoder", "decoder"]
    res_unmatched = refactored_parameter_accounting(CANONICAL_MANIFEST, typo_prefixes)
    is_equiv_unmatched, _, _ = verify_equivalence(CANONICAL_MANIFEST, typo_prefixes)

    expected = {
        "canonical": {
            "total_parameters": 120,
            "trainable_parameters": 20,
            "frozen_parameters": 100,
            "unmatched_prefixes": [],
            "refactoring_equivalence": True,
        },
        "unmatched_scenario": {
            "total_parameters": 120,
            "trainable_parameters": 20,
            "frozen_parameters": 100,
            "unmatched_prefixes": ["decoder"],
            "refactoring_equivalence": True,
        },
    }

    actual = {
        "canonical": {
            "total_parameters": res_canonical["total_parameters"],
            "trainable_parameters": res_canonical["trainable_parameters"],
            "frozen_parameters": res_canonical["frozen_parameters"],
            "unmatched_prefixes": res_canonical["unmatched_prefixes"],
            "refactoring_equivalence": is_equiv,
        },
        "unmatched_scenario": {
            "total_parameters": res_unmatched["total_parameters"],
            "trainable_parameters": res_unmatched["trainable_parameters"],
            "frozen_parameters": res_unmatched["frozen_parameters"],
            "unmatched_prefixes": res_unmatched["unmatched_prefixes"],
            "refactoring_equivalence": is_equiv_unmatched,
        },
    }

    # Step 4: Explicit assertions (exits non-zero if fails)
    assert actual["canonical"]["total_parameters"] == 120, "Total parameters must be 120!"
    assert actual["canonical"]["trainable_parameters"] == 20, "Trainable parameters must be 20!"
    assert actual["canonical"]["frozen_parameters"] == 100, "Frozen parameters must be 100!"
    assert actual["canonical"]["refactoring_equivalence"] is True, "Refactoring equivalence failed on canonical fixture!"

    assert actual["unmatched_scenario"]["total_parameters"] == 120
    assert actual["unmatched_scenario"]["trainable_parameters"] == 20
    assert actual["unmatched_scenario"]["unmatched_prefixes"] == ["decoder"], "Must report unmatched 'decoder' prefix!"
    assert actual["unmatched_scenario"]["refactoring_equivalence"] is True, "Refactoring equivalence failed on unmatched prefix fixture!"

    evidence = {
        "task_id": "R04-T026",
        "student": "Naitik Das (2601010445)",
        "tool_versions": gather_tool_versions(),
        "inputs": {
            "manifest": [{"name": e.name, "count": e.count} for e in CANONICAL_MANIFEST],
            "canonical_freeze_prefixes": CANONICAL_FREEZE_PREFIXES,
            "typo_freeze_prefixes": typo_prefixes,
        },
        "expected": expected,
        "actual": actual,
        "test_suite_status": "ALL_TESTS_PASSED",
        "unittest_output": test_run.stderr.strip() or test_run.stdout.strip(),
    }

    evidence_path = os.path.join(OUTPUT_DIR, "evidence.json")
    with open(evidence_path, "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)

    summary_path = os.path.join(OUTPUT_DIR, "check_summary.txt")
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("=== TASK R04-T026 AUTOMATED CHECK SUMMARY ===\n")
        f.write(f"Python: {evidence['tool_versions']['python_version']}\n")
        f.write(f"Git: {evidence['tool_versions']['git_version']}\n")
        f.write(f"Platform: {evidence['tool_versions']['platform']}\n\n")
        f.write(f"Manifest: {[f'{e.name}:{e.count}' for e in CANONICAL_MANIFEST]}\n")
        f.write(f"Canonical Freeze: {CANONICAL_FREEZE_PREFIXES}\n")
        f.write(f"Total Parameters: {actual['canonical']['total_parameters']} (Expected: 120)\n")
        f.write(f"Trainable Parameters: {actual['canonical']['trainable_parameters']} (Expected: 20)\n")
        f.write(f"Frozen Parameters: {actual['canonical']['frozen_parameters']} (Expected: 100)\n")
        f.write(f"Refactoring Equivalence: {actual['canonical']['refactoring_equivalence']}\n\n")
        f.write(f"Typo Prefixes: {typo_prefixes}\n")
        f.write(f"Reported Unmatched Prefixes: {actual['unmatched_scenario']['unmatched_prefixes']}\n")
        f.write(f"\nUnit Test Run:\n{evidence['unittest_output']}\n")
        f.write("\nSTATUS: PASS\n")

    print(f"[*] Checks passed successfully! Evidence saved to:\n  - {evidence_path}\n  - {summary_path}")


if __name__ == "__main__":
    run_checks()
