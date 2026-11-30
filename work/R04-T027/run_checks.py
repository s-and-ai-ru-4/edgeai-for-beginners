#!/usr/bin/env python3
"""
Automated checks for R04-T027: Model Manifest Selection (Module02/01.PhiFamily.md).

What this script verifies:
  1. All unit tests pass (python3 -m unittest discover).
  2. Canonical scenario produces the expected eligible/excluded result.
  3. The Fixture-B RAM exclusion reason contains the required fragment.
  4. A deliberately wrong result causes assert_regression() to raise AssertionError.

Outputs:
  - work/R04-T027/evidence.json   (machine-readable)
  - work/R04-T027/check_summary.txt (human-readable)
"""

import json
import os
import subprocess
import sys
import time

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LAB_DIR = os.path.join(REPO_ROOT, "Module02", "applied-labs", "r04-t027")
WORK_DIR = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, LAB_DIR)

from example import (  # noqa: E402
    CANONICAL_RAM_BUDGET_GB,
    CANONICAL_REQUESTED_CONTEXT,
    assert_regression,
    run_canonical_scenario,
)


def run_unit_tests() -> dict:
    """Run unittest discover and return a result dict."""
    cmd = [
        sys.executable, "-m", "unittest", "discover",
        "-s", LAB_DIR,
        "-p", "test_*.py",
        "-v",
    ]
    start = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=REPO_ROOT)
    elapsed = round(time.time() - start, 3)

    output = proc.stderr + proc.stdout  # unittest writes to stderr by default
    # Count tests run
    test_count = 0
    for line in output.splitlines():
        if line.startswith("Ran "):
            parts = line.split()
            if len(parts) >= 2 and parts[1].isdigit():
                test_count = int(parts[1])
                break

    return {
        "passed": proc.returncode == 0,
        "returncode": proc.returncode,
        "test_count": test_count,
        "elapsed_s": elapsed,
        "output": output.strip(),
    }


def run_canonical_check() -> dict:
    """Run the canonical scenario and verify contract."""
    result = run_canonical_scenario()

    eligible_ids = result["eligible_ids"]
    excluded = result["excluded"]
    expected_eligible = ["fixture-a"]
    expected_excluded = ["fixture-b"]
    fragment = "RAM requirement (8.0 GB) exceeds budget (6.0 GB)"

    checks = {
        "eligible_correct": eligible_ids == expected_eligible,
        "excluded_correct": list(excluded.keys()) == expected_excluded,
        "exclusion_reason_correct": any(
            fragment in r for r in excluded.get("fixture-b", [])
        ),
    }
    all_pass = all(checks.values())
    return {
        "passed": all_pass,
        "eligible_ids": eligible_ids,
        "excluded_ids": list(excluded.keys()),
        "fixture_b_reasons": excluded.get("fixture-b", []),
        "sub_checks": checks,
        "ram_budget_gb": CANONICAL_RAM_BUDGET_GB,
        "requested_context": CANONICAL_REQUESTED_CONTEXT,
    }


def run_regression_check() -> dict:
    """Run assert_regression on the canonical result."""
    result = run_canonical_scenario()
    try:
        assert_regression(result)
        return {"passed": True, "detail": "assert_regression raised no error"}
    except AssertionError as exc:
        return {"passed": False, "detail": str(exc)}


def run_fault_detection_check() -> dict:
    """Verify that a deliberately wrong result causes assert_regression to fail."""
    tampered = {
        "eligible_ids": ["fixture-b"],  # wrong
        "excluded": {},
    }
    try:
        assert_regression(tampered)
        return {
            "passed": False,
            "detail": "assert_regression did NOT raise on tampered input — fault detection broken",
        }
    except AssertionError:
        return {
            "passed": True,
            "detail": "assert_regression correctly raised AssertionError on tampered input",
        }


def main() -> int:
    print("=" * 60)
    print("R04-T027 Automated Checks")
    print("=" * 60)

    results = {}
    all_pass = True

    print("\n[1/4] Unit tests ...")
    ut = run_unit_tests()
    results["unit_tests"] = ut
    if ut["passed"] and ut["test_count"] > 0:
        print(f"  PASS  {ut['test_count']} tests in {ut['elapsed_s']}s")
    else:
        print(f"  FAIL  returncode={ut['returncode']}, test_count={ut['test_count']}")
        all_pass = False

    print("\n[2/4] Canonical scenario ...")
    cc = run_canonical_check()
    results["canonical_check"] = cc
    if cc["passed"]:
        print(f"  PASS  eligible={cc['eligible_ids']}, excluded={cc['excluded_ids']}")
    else:
        print(f"  FAIL  sub_checks={cc['sub_checks']}")
        all_pass = False

    print("\n[3/4] Regression assert ...")
    rc = run_regression_check()
    results["regression_check"] = rc
    if rc["passed"]:
        print(f"  PASS  {rc['detail']}")
    else:
        print(f"  FAIL  {rc['detail']}")
        all_pass = False

    print("\n[4/4] Fault-detection ...")
    fd = run_fault_detection_check()
    results["fault_detection"] = fd
    if fd["passed"]:
        print(f"  PASS  {fd['detail']}")
    else:
        print(f"  FAIL  {fd['detail']}")
        all_pass = False

    # ---- Write evidence ----
    evidence = {
        "task": "R04-T027",
        "issue": 35,
        "lab_dir": "Module02/applied-labs/r04-t027",
        "lesson_file": "Module02/01.PhiFamily.md",
        "all_pass": all_pass,
        "checks": results,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    evidence_path = os.path.join(WORK_DIR, "evidence.json")
    with open(evidence_path, "w") as f:
        json.dump(evidence, f, indent=2)

    summary_lines = [
        "R04-T027 Check Summary",
        "=" * 40,
        f"Overall: {'PASS' if all_pass else 'FAIL'}",
        f"Unit tests: {'PASS' if results['unit_tests']['passed'] else 'FAIL'} "
        f"({results['unit_tests']['test_count']} tests)",
        f"Canonical scenario: {'PASS' if results['canonical_check']['passed'] else 'FAIL'}",
        f"Regression assert: {'PASS' if results['regression_check']['passed'] else 'FAIL'}",
        f"Fault detection: {'PASS' if results['fault_detection']['passed'] else 'FAIL'}",
        f"Timestamp: {evidence['timestamp']}",
    ]
    summary_path = os.path.join(WORK_DIR, "check_summary.txt")
    with open(summary_path, "w") as f:
        f.write("\n".join(summary_lines) + "\n")

    print("\n" + "=" * 60)
    print(f"Overall: {'ALL PASS' if all_pass else 'SOME CHECKS FAILED'}")
    print(f"Evidence: {evidence_path}")
    print(f"Summary:  {summary_path}")
    print("=" * 60)
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
