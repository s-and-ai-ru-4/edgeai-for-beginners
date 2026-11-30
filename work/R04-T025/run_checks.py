#!/usr/bin/env python3
"""
Automated check script for Task R04-T025.
Validates capability negotiation with an offline service adapter and pre-dispatch gating.
Records evidence including inputs, expected vs actual outputs, tool versions, and mock limitations.
Exits non-zero if any check fails.
"""

import json
import os
import platform
import subprocess
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LAB_DIR = os.path.join(REPO_ROOT, "Module08", "applied-labs", "r04-t025")
OUTPUT_DIR = os.path.abspath(os.path.dirname(__file__))

if LAB_DIR not in sys.path:
    sys.path.insert(0, LAB_DIR)

from example import (
    CANONICAL_CLIENT_CAPABILITIES,
    CANONICAL_SERVER_CAPABILITIES,
    OfflineCapabilityServiceAdapter,
    run_canonical_scenario,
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
    print(f"[*] Running Task R04-T025 checks from {REPO_ROOT}...")

    # Step 1: Run unittests via discover
    cmd = [
        sys.executable,
        "-m",
        "unittest",
        "discover",
        "-s",
        "Module08/applied-labs/r04-t025",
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
    out = run_canonical_scenario()

    expected = {
        "negotiated": ["tools"],
        "resources_status": "REJECTED",
        "resources_dispatched": False,
        "tools_status": "DISPATCHED",
        "tools_dispatched": True,
        "adapter_calls_count": 1,
    }

    actual = {
        "negotiated": out["negotiated"],
        "resources_status": out["resources_result"]["status"],
        "resources_dispatched": out["resources_result"]["dispatched"],
        "tools_status": out["tools_result"]["status"],
        "tools_dispatched": out["tools_result"]["dispatched"],
        "adapter_calls_count": out["adapter_dispatched_count"],
        "adapter_dispatched_calls": out["adapter_dispatched_calls"],
    }

    # Step 3: Explicit assertions (exits non-zero if fails)
    assert actual["negotiated"] == expected["negotiated"], "Negotiated set does not match expected!"
    assert actual["resources_status"] == expected["resources_status"], "Calling 'resources' must be REJECTED!"
    assert actual["resources_dispatched"] is False, "Calling 'resources' must NOT be dispatched to adapter!"
    assert actual["tools_status"] == expected["tools_status"], "Calling 'tools' must be DISPATCHED!"
    assert actual["tools_dispatched"] is True, "Calling 'tools' must be dispatched to adapter!"
    assert actual["adapter_calls_count"] == expected["adapter_calls_count"], "Adapter should only receive negotiated calls!"

    evidence = {
        "task_id": "R04-T025",
        "student": "Naitik Das (2601010445)",
        "tool_versions": gather_tool_versions(),
        "inputs": {
            "client_capabilities": sorted(list(CANONICAL_CLIENT_CAPABILITIES)),
            "server_capabilities": sorted(list(CANONICAL_SERVER_CAPABILITIES)),
        },
        "expected": expected,
        "actual": actual,
        "test_suite_status": "ALL_TESTS_PASSED",
        "mock_limitations": out["mock_limitations"],
        "unittest_output": test_run.stderr.strip() or test_run.stdout.strip(),
    }

    evidence_path = os.path.join(OUTPUT_DIR, "evidence.json")
    with open(evidence_path, "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)

    summary_path = os.path.join(OUTPUT_DIR, "check_summary.txt")
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("=== TASK R04-T025 AUTOMATED CHECK SUMMARY ===\n")
        f.write(f"Python: {evidence['tool_versions']['python_version']}\n")
        f.write(f"Git: {evidence['tool_versions']['git_version']}\n")
        f.write(f"Platform: {evidence['tool_versions']['platform']}\n\n")
        f.write(f"Client Capabilities: {evidence['inputs']['client_capabilities']}\n")
        f.write(f"Server Capabilities: {evidence['inputs']['server_capabilities']}\n")
        f.write(f"Negotiated Capabilities: {actual['negotiated']}\n")
        f.write(f"Calling 'resources': {actual['resources_status']} (dispatched={actual['resources_dispatched']})\n")
        f.write(f"Calling 'tools': {actual['tools_status']} (dispatched={actual['tools_dispatched']})\n")
        f.write(f"Adapter Received Calls: {actual['adapter_calls_count']}\n\n")
        f.write("Identified Mock Limitations:\n")
        for lim in evidence["mock_limitations"]:
            f.write(f" - {lim}\n")
        f.write(f"\nUnit Test Run:\n{evidence['unittest_output']}\n")
        f.write("\nSTATUS: PASS\n")

    print(f"[*] Checks passed successfully! Evidence saved to:\n  - {evidence_path}\n  - {summary_path}")


if __name__ == "__main__":
    run_checks()
