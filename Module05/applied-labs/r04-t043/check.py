#!/usr/bin/env python3
"""Offline check for the R04-T043 teacher/student cross-entropy example.

Run from the repository root:

    python3 Module05/applied-labs/r04-t043/check.py
    python3 Module05/applied-labs/r04-t043/check.py --break

Saves the inputs, the expected and actual results, and the tool versions into
work/R04-T043/ and exits non-zero if any assertion fails.
"""

import argparse
import json
import math
import platform
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from example import (  # noqa: E402  (import after sys.path setup)
    FLOOR,
    SUM_TOLERANCE,
    DistributionError,
    cross_entropy_with_trace,
    trace_invariant_error,
    trace_sum,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
WORK_DIR = REPO_ROOT / "work" / "R04-T043"
VALUE_TOLERANCE = 1e-9

SCENARIOS = [
    {
        "name": "normal: teacher [1, 0] vs student [0.5, 0.5]",
        "kind": "normal",
        "teacher": [1.0, 0.0],
        "student": [0.5, 0.5],
        "expected_value": math.log(2.0),
    },
    {
        "name": "boundary: identical one-hot distributions",
        "kind": "boundary",
        "teacher": [1.0, 0.0],
        "student": [1.0, 0.0],
        "expected_value": 0.0,
    },
    {
        "name": "boundary: zero in student where teacher is nonzero",
        "kind": "boundary",
        "teacher": [1.0, 0.0],
        "student": [0.0, 1.0],
        "expected_value": -math.log(FLOOR),
    },
    {
        "name": "boundary: single-element distributions",
        "kind": "boundary",
        "teacher": [1.0],
        "student": [1.0],
        "expected_value": 0.0,
    },
    {
        "name": "failure: negative teacher probability",
        "kind": "failure",
        "teacher": [1.5, -0.5],
        "student": [0.5, 0.5],
        "expected_error": "DistributionError",
    },
    {
        "name": "failure: student probabilities do not sum to 1",
        "kind": "failure",
        "teacher": [1.0, 0.0],
        "student": [0.5, 0.4],
        "expected_error": "DistributionError",
    },
    {
        "name": "failure: teacher and student lengths differ",
        "kind": "failure",
        "teacher": [0.5, 0.5],
        "student": [0.5, 0.25, 0.25],
        "expected_error": "DistributionError",
    },
    {
        "name": "failure: empty distributions",
        "kind": "failure",
        "teacher": [],
        "student": [],
        "expected_error": "DistributionError",
    },
]


def execute(scenario, break_expected=False):
    """Run one scenario and return a record of what was expected and observed."""
    record = {
        "name": scenario["name"],
        "kind": scenario["kind"],
        "teacher": scenario["teacher"],
        "student": scenario["student"],
    }

    if "expected_error" in scenario:
        record["expected_error"] = scenario["expected_error"]
        try:
            cross_entropy_with_trace(scenario["teacher"], scenario["student"])
        except DistributionError as error:
            record["actual"] = f"raised DistributionError: {error}"
            record["passed"] = True
        except Exception as error:  # noqa: BLE001 - any other error is a failure
            record["actual"] = f"raised {type(error).__name__}: {error}"
            record["passed"] = False
        else:
            record["actual"] = "no error raised"
            record["passed"] = False
        return record

    result = cross_entropy_with_trace(scenario["teacher"], scenario["student"])
    expected_value = scenario["expected_value"]
    if break_expected:
        # Deliberately wrong expectation, so the check must fail.
        expected_value = expected_value + 1.0

    invariant_error = trace_invariant_error(result)
    record.update(
        {
            "expected_value": expected_value,
            "actual_value": result.value,
            "trace_sum": trace_sum(result),
            "invariant_error": invariant_error,
            "trace": [step.as_dict() for step in result.trace],
        }
    )
    record["value_ok"] = abs(result.value - expected_value) <= VALUE_TOLERANCE
    record["invariant_ok"] = invariant_error <= VALUE_TOLERANCE
    record["passed"] = record["value_ok"] and record["invariant_ok"]
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--break",
        dest="break_expected",
        action="store_true",
        help="inject a deliberately wrong expected result so the check fails",
    )
    args = parser.parse_args(argv)

    if args.break_expected:
        print("--break: injecting a wrong expected value for scenario 1")

    records = [
        execute(scenario, break_expected=args.break_expected and index == 0)
        for index, scenario in enumerate(SCENARIOS)
    ]

    for record in records:
        status = "PASS" if record["passed"] else "FAIL"
        if "expected_value" in record:
            detail = (
                f"expected {record['expected_value']:.12f}, "
                f"actual {record['actual_value']:.12f}, "
                f"trace sum {record['trace_sum']:.12f}"
            )
        else:
            detail = f"expected {record['expected_error']}, actual {record['actual']}"
        print(f"[{status}] {record['name']}: {detail}")

    passed = sum(1 for record in records if record["passed"])
    print(f"{passed}/{len(records)} scenarios passed")

    WORK_DIR.mkdir(parents=True, exist_ok=True)
    inputs = {
        "floor": FLOOR,
        "sum_tolerance": SUM_TOLERANCE,
        "value_tolerance": VALUE_TOLERANCE,
        "break": args.break_expected,
        "scenarios": [
            {
                "name": scenario["name"],
                "kind": scenario["kind"],
                "teacher": scenario["teacher"],
                "student": scenario["student"],
                "expected_value": scenario.get("expected_value"),
                "expected_error": scenario.get("expected_error"),
            }
            for scenario in SCENARIOS
        ],
    }
    (WORK_DIR / "inputs.json").write_text(
        json.dumps(inputs, indent=2) + "\n", encoding="utf-8"
    )
    (WORK_DIR / "results.json").write_text(
        json.dumps(
            {
                "break": args.break_expected,
                "passed": passed,
                "total": len(records),
                "records": records,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (WORK_DIR / "tool_versions.json").write_text(
        json.dumps(
            {
                "python": platform.python_version(),
                "python_implementation": platform.python_implementation(),
                "platform": platform.platform(),
                "unittest_run_from": str(REPO_ROOT),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"wrote inputs.json, results.json and tool_versions.json to {WORK_DIR}")

    failures = [record["name"] for record in records if not record["passed"]]
    if failures:
        raise AssertionError(
            f"{len(failures)} scenario(s) failed: " + "; ".join(failures)
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
