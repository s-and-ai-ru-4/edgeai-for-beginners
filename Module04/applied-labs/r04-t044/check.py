"""Reproducible check for the R04-T044 optimization-stage ordering lab.

Run from the repository root:

    python3 Module04/applied-labs/r04-t044/check.py
    python3 Module04/applied-labs/r04-t044/check.py --break   # must FAIL

Inputs, expected-vs-actual results and tool versions are written to
work/R04-T044/. Exits nonzero (AssertionError) if any assertion fails.
"""

import argparse
import json
import platform
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
REPO_ROOT = LAB_DIR.parents[2]
WORK_DIR = REPO_ROOT / "work" / "R04-T044"

sys.path.insert(0, str(LAB_DIR))

from example import (  # noqa: E402  (import after sys.path setup)
    DeterministicAdapter,
    PlanValidationError,
    run_plan,
    validate_plan,
)

ACCEPTED_PLAN = [
    {"stage": "export", "input": "base-model", "output": "export-1"},
    {"stage": "quantize", "input": "export-1", "output": "quantize-1"},
    {"stage": "benchmark", "input": "quantize-1", "output": "benchmark-1"},
]

SCENARIOS = [
    {
        "name": "normal: export, quantize, benchmark",
        "plan": ACCEPTED_PLAN,
        "expect": {
            "accepted": True,
            "error": None,
            "records": [
                {"stage": "export", "input_artifact_id": "base-model", "output_artifact_id": "export-1"},
                {"stage": "quantize", "input_artifact_id": "export-1", "output_artifact_id": "quantize-1"},
                {"stage": "benchmark", "input_artifact_id": "quantize-1", "output_artifact_id": "benchmark-1"},
            ],
        },
    },
    {
        "name": "boundary: single stage plan",
        "plan": [{"stage": "export", "input": "base-model", "output": "export-1"}],
        "expect": {
            "accepted": True,
            "error": None,
            "records": [
                {"stage": "export", "input_artifact_id": "base-model", "output_artifact_id": "export-1"},
            ],
        },
    },
    {
        "name": "boundary: empty plan (accepted, nothing to run)",
        "plan": [],
        "expect": {"accepted": True, "error": None, "records": []},
    },
    {
        "name": "failure: benchmark before quantize",
        "plan": [
            {"stage": "export", "input": "base-model", "output": "export-1"},
            {"stage": "benchmark", "input": "export-1", "output": "benchmark-1"},
            {"stage": "quantize", "input": "export-1", "output": "quantize-1"},
        ],
        "expect": {
            "accepted": False,
            "error": "PlanValidationError",
            "records": [],
            "adapter_calls": 0,
        },
    },
    {
        "name": "failure: quantize before export",
        "plan": [
            {"stage": "quantize", "input": "base-model", "output": "quantize-1"},
            {"stage": "export", "input": "base-model", "output": "export-1"},
        ],
        "expect": {
            "accepted": False,
            "error": "PlanValidationError",
            "records": [],
            "adapter_calls": 0,
        },
    },
    {
        "name": "failure: unknown artifact reference",
        "plan": [{"stage": "export", "input": "mystery-model", "output": "export-1"}],
        "expect": {
            "accepted": False,
            "error": "PlanValidationError",
            "records": [],
            "adapter_calls": 0,
        },
    },
]


def execute(scenario):
    """Run one scenario and describe what actually happened."""
    adapter = DeterministicAdapter()
    actual = {"accepted": False, "error": None, "records": [], "adapter_calls": 0}
    try:
        validate_plan(scenario["plan"])
        records = run_plan(scenario["plan"], adapter)
    except PlanValidationError as error:
        actual["error"] = type(error).__name__
        actual["error_message"] = str(error)
    else:
        actual["accepted"] = True
        actual["records"] = [record.as_dict() for record in records]
    actual["adapter_calls"] = len(adapter.calls)
    return actual


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--break",
        action="store_true",
        dest="break_expected",  # "break" is a Python keyword, so keep the dest distinct
        help="inject a deliberately wrong expected result so the check fails",
    )
    args = parser.parse_args(argv)

    WORK_DIR.mkdir(parents=True, exist_ok=True)

    expectations = []
    for scenario in SCENARIOS:
        expect = dict(scenario["expect"])
        expect.setdefault("adapter_calls", len(expect["records"]))
        expectations.append({"name": scenario["name"], "plan": scenario["plan"], "expect": expect})

    if args.break_expected:
        # Deliberate fault injection: claim the exported artifact is named
        # "export-99". Everything else about the run is unchanged.
        expectations[0]["expect"]["records"][0]["output_artifact_id"] = "export-99"
        print("--break: injected a wrong expected artifact id for scenario 1\n")

    results = []
    failures = []
    for expectation, scenario in zip(expectations, SCENARIOS):
        actual = execute(scenario)
        ok = all(actual.get(key) == value for key, value in expectation["expect"].items())
        results.append({"name": expectation["name"], "expected": expectation["expect"], "actual": actual, "ok": ok})
        print(f"{'PASS' if ok else 'FAIL'}  {expectation['name']}")
        if not ok:
            failures.append(expectation["name"])
            print(f"      expected: {json.dumps(expectation['expect'], sort_keys=True)}")
            print(f"      actual:   {json.dumps(actual, sort_keys=True)}")

    tool_versions = {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "third_party_dependencies": "none (Python standard library only)",
    }

    (WORK_DIR / "inputs.json").write_text(
        json.dumps({"scenarios": expectations, "break_flag": args.break_expected}, indent=2) + "\n",
        encoding="utf-8",
    )
    (WORK_DIR / "results.json").write_text(
        json.dumps({"results": results, "failures": failures}, indent=2) + "\n",
        encoding="utf-8",
    )
    (WORK_DIR / "tool_versions.json").write_text(
        json.dumps(tool_versions, indent=2) + "\n", encoding="utf-8"
    )

    print(f"\nwrote {WORK_DIR.relative_to(REPO_ROOT)}/inputs.json, results.json, tool_versions.json")
    print(f"python {tool_versions['python_version']} ({tool_versions['python_implementation']})")

    assert not failures, f"{len(failures)} scenario(s) failed: {', '.join(failures)}"
    print(f"all {len(results)} scenarios matched their expected results")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
