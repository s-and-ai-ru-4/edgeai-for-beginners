#!/usr/bin/env python3
"""
Automated check script for Task R04-T023.
Validates the example implementation, runs unit tests, and records evidence
including inputs, expected vs actual outputs, and tool versions.
Exits non-zero if any check fails.
"""

import json
import os
import platform
import subprocess
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LAB_DIR = os.path.join(REPO_ROOT, "Module02", "applied-labs", "r04-t023")
OUTPUT_DIR = os.path.abspath(os.path.dirname(__file__))

# Add lab directory to sys.path
if LAB_DIR not in sys.path:
    sys.path.insert(0, LAB_DIR)

from example import (
    CANONICAL_FIXTURES,
    compare_selection_approaches,
    select_eligible_direct,
    select_eligible_independent_table,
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
    print(f"[*] Running checks from {REPO_ROOT}...")

    # Step 1: Run unittests via discover
    cmd = [
        sys.executable,
        "-m",
        "unittest",
        "discover",
        "-s",
        "Module02/applied-labs/r04-t023",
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

    # Step 2: Evaluate canonical scenario
    ram_budget = 6.0
    requested_context = 1024

    direct_res = select_eligible_direct(CANONICAL_FIXTURES, ram_budget, requested_context)
    table_res = select_eligible_independent_table(CANONICAL_FIXTURES, ram_budget, requested_context)
    comparison = compare_selection_approaches(CANONICAL_FIXTURES, ram_budget, requested_context)

    expected = {
        "eligible_ids": ["fixture-a"],
        "excluded_ids": ["fixture-b"],
        "fixture_b_failure_reason_contains": "RAM",
        "consensus": True,
    }

    actual = {
        "direct_eligible_ids": direct_res["eligible_ids"],
        "table_eligible_ids": table_res["eligible_ids"],
        "direct_excluded_ids": list(direct_res["excluded"].keys()),
        "table_excluded_ids": list(table_res["excluded"].keys()),
        "consensus": comparison["consensus"],
        "direct_excluded_details": direct_res["excluded"],
    }

    # Step 3: Explicit assertions (exits non-zero if fails)
    assert actual["direct_eligible_ids"] == expected["eligible_ids"], "Direct eligible models do not match expected!"
    assert actual["table_eligible_ids"] == expected["eligible_ids"], "Table eligible models do not match expected!"
    assert actual["direct_excluded_ids"] == expected["excluded_ids"], "Direct excluded models do not match expected!"
    assert actual["table_excluded_ids"] == expected["excluded_ids"], "Table excluded models do not match expected!"
    assert actual["consensus"] is True, "Consensus between approaches failed!"
    assert any("RAM" in msg for msg in direct_res["excluded"]["fixture-b"]), "Fixture B failure reason must mention RAM!"

    evidence = {
        "task_id": "R04-T023",
        "student": "Naitik Das (2601010445)",
        "tool_versions": gather_tool_versions(),
        "inputs": {
            "ram_budget_gb": ram_budget,
            "requested_context_tokens": requested_context,
            "fixtures": [
                {
                    "model_id": f.model_id,
                    "display_name": f.display_name,
                    "min_ram_gb": f.min_ram_gb,
                    "max_context_tokens": f.max_context_tokens,
                }
                for f in CANONICAL_FIXTURES
            ],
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
        f.write("=== TASK R04-T023 AUTOMATED CHECK SUMMARY ===\n")
        f.write(f"Python: {evidence['tool_versions']['python_version']}\n")
        f.write(f"Git: {evidence['tool_versions']['git_version']}\n")
        f.write(f"Platform: {evidence['tool_versions']['platform']}\n\n")
        f.write(f"Inputs: RAM budget = {ram_budget} GB, Context = {requested_context} tokens\n")
        f.write(f"Expected Eligible: {expected['eligible_ids']}\n")
        f.write(f"Actual Direct Eligible: {actual['direct_eligible_ids']}\n")
        f.write(f"Actual Table Eligible: {actual['table_eligible_ids']}\n")
        f.write(f"Consensus: {actual['consensus']}\n")
        f.write(f"Exclusion Details: {actual['direct_excluded_details']}\n\n")
        f.write(f"Unit Test Run:\n{evidence['unittest_output']}\n")
        f.write("\nSTATUS: PASS\n")

    print(f"[*] Checks passed successfully! Evidence saved to:\n  - {evidence_path}\n  - {summary_path}")


if __name__ == "__main__":
    run_checks()
