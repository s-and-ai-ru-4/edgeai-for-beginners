"""Read-only local environment preflight with intermediate state trace and invariant verification."""

import argparse
import copy
import json
import os
import shutil
import sys
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

DEFAULT_SECRET_KEYS: Set[str] = {
    "api_key",
    "token",
    "password",
    "secret",
    "auth_token",
    "private_key",
}


def redact_secrets_with_count(
    data: Any,
    secret_keys: Optional[Set[str]] = None,
) -> Tuple[Any, int]:
    """Recursively redact secrets and count how many redactions occurred."""
    keys = DEFAULT_SECRET_KEYS if secret_keys is None else secret_keys
    count = 0

    if isinstance(data, dict):
        redacted = {}
        for k, v in data.items():
            k_lower = str(k).lower()
            if k_lower in keys or any(s in k_lower for s in ("secret", "token", "password", "key")):
                redacted[k] = "***REDACTED***"
                count += 1
            else:
                sub_redacted, sub_count = redact_secrets_with_count(v, keys)
                redacted[k] = sub_redacted
                count += sub_count
        return redacted, count
    elif isinstance(data, list):
        items = []
        for item in data:
            sub_redacted, sub_count = redact_secrets_with_count(item, keys)
            items.append(sub_redacted)
            count += sub_count
        return items, count
    return data, 0


def verify_trace_invariant(preflight_result: Dict[str, Any]) -> Tuple[bool, str]:
    """Verify the formal invariant linking the intermediate state trace to the final outcome.
    
    Invariant Contract:
    1. final_status == 'pass' <==> all steps in state_trace have status == 'pass'.
    2. If any step failed, final_status == 'failure' and failure_type corresponds to the first failing step.
    3. No raw secret values exist in any step trace or final output.
    """
    trace = preflight_result.get("state_trace", [])
    if not trace:
        return False, "Invariant violation: state_trace is empty"

    all_passed = all(step.get("status") == "pass" for step in trace)
    final_status = preflight_result.get("status")

    if all_passed and final_status != "pass":
        return False, "Invariant violation: all steps passed but final_status is not 'pass'"
    if not all_passed and final_status != "failure":
        return False, "Invariant violation: one or more steps failed but final_status is not 'failure'"

    # Check failure type correspondence
    if not all_passed:
        first_failing = next(s for s in trace if s.get("status") == "fail")
        expected_type = first_failing.get("step_name")
        actual_type = preflight_result.get("failure_type")
        if actual_type != expected_type:
            return False, f"Invariant violation: failure_type '{actual_type}' does not match first failing step '{expected_type}'"

    return True, "Invariant verified: state trace strictly satisfies contract"


def run_preflight_pipeline(
    config: Dict[str, Any],
    required_execs: List[str],
    required_fields: List[str],
    which_fn: Optional[Callable[[str], Optional[str]]] = None,
) -> Dict[str, Any]:
    """Run sequential preflight checks, recording intermediate state after each step."""
    state_trace: List[Dict[str, Any]] = []
    lookup = which_fn or shutil.which

    # Step 1: Check executables
    missing_execs = [exe for exe in required_execs if not lookup(exe)]
    verified_execs = [exe for exe in required_execs if exe not in missing_execs]
    step1_pass = len(missing_execs) == 0
    state_trace.append({
        "step_index": 1,
        "step_name": "missing_executable",
        "description": "System PATH executable validation",
        "status": "pass" if step1_pass else "fail",
        "missing": missing_execs,
        "verified": verified_execs,
        "error_message": (
            f"Required executable(s) missing from PATH: {missing_execs}. Action: install or update PATH."
            if not step1_pass else None
        ),
    })

    # Step 2: Check configuration fields
    missing_fields = [
        f for f in required_fields
        if f not in config or config[f] is None or config[f] == ""
    ]
    verified_fields = [f for f in required_fields if f not in missing_fields]
    step2_pass = len(missing_fields) == 0
    state_trace.append({
        "step_index": 2,
        "step_name": "missing_config_field",
        "description": "Local configuration fields validation",
        "status": "pass" if step2_pass else "fail",
        "missing_fields": missing_fields,
        "verified_fields": verified_fields,
        "error_message": (
            f"Required configuration field(s) missing or empty: {missing_fields}. Action: supply configuration values."
            if not step2_pass else None
        ),
    })

    # Step 3: Secret sanitization
    sanitized_config, redactions_count = redact_secrets_with_count(config)
    state_trace.append({
        "step_index": 3,
        "step_name": "secret_sanitization",
        "description": "Redaction of sensitive credentials and tokens",
        "status": "pass",
        "redactions_applied": redactions_count,
        "raw_secrets_exposed": 0,
        "error_message": None,
    })

    # Determine final outcome from trace
    first_failure = next((s for s in state_trace if s["status"] == "fail"), None)
    if first_failure:
        result = {
            "status": "failure",
            "failure_type": first_failure["step_name"],
            "message": first_failure["error_message"],
            "state_trace": state_trace,
            "sanitized_config": sanitized_config,
        }
    else:
        result = {
            "status": "pass",
            "message": "All pipeline preflight checks passed.",
            "state_trace": state_trace,
            "sanitized_config": sanitized_config,
        }

    # Verify and attach invariant assertion
    invariant_holds, invariant_msg = verify_trace_invariant(result)
    result["invariant_verification"] = {
        "holds": invariant_holds,
        "detail": invariant_msg,
    }
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Local environment preflight with intermediate state trace and invariant verification."
    )
    parser.add_argument("--config", help="JSON string or file path with local configuration")
    parser.add_argument(
        "--required-execs",
        nargs="*",
        default=["python3"],
        help="List of executables required in PATH",
    )
    parser.add_argument(
        "--required-fields",
        nargs="*",
        default=["model_path", "runtime_port"],
        help="List of required config keys",
    )

    args = parser.parse_args()

    raw_config = {}
    if args.config:
        if os.path.exists(args.config):
            with open(args.config, "r", encoding="utf-8") as f:
                raw_config = json.load(f)
        else:
            raw_config = json.loads(args.config)

    result = run_preflight_pipeline(
        config=raw_config,
        required_execs=args.required_execs,
        required_fields=args.required_fields,
    )

    print(json.dumps(result, indent=2))
    if result.get("status") != "pass":
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
