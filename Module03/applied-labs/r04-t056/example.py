"""Read-only local environment preflight with failure diagnosis and recovery."""

import argparse
import json
import os
import shutil
import sys
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

DEFAULT_SECRET_KEYS = {"api_key", "token", "password", "secret", "auth_token", "private_key"}


def redact_secrets(data: Any, secret_keys: Optional[Set[str]] = None) -> Any:
    """Recursively redact sensitive field values from dictionaries and collections."""
    keys_to_redact = DEFAULT_SECRET_KEYS if secret_keys is None else secret_keys
    if isinstance(data, dict):
        redacted = {}
        for key, value in data.items():
            if str(key).lower() in keys_to_redact or any(s in str(key).lower() for s in ("secret", "token", "password", "key")):
                redacted[key] = "***REDACTED***"
            else:
                redacted[key] = redact_secrets(value, keys_to_redact)
        return redacted
    elif isinstance(data, list):
        return [redact_secrets(item, keys_to_redact) for item in data]
    return data


def check_executables(
    required_execs: List[str],
    which_fn: Optional[Callable[[str], Optional[str]]] = None,
) -> Tuple[bool, List[str]]:
    """Verify that required executables exist on the system PATH without running them."""
    lookup = which_fn or shutil.which
    missing = []
    for exe in required_execs:
        if not lookup(exe):
            missing.append(exe)
    return len(missing) == 0, missing


def check_config_fields(
    config: Dict[str, Any],
    required_fields: List[str],
) -> Tuple[bool, List[str]]:
    """Verify required configuration fields exist and are not empty/None."""
    missing = []
    for field in required_fields:
        if field not in config or config[field] is None or config[field] == "":
            missing.append(field)
    return len(missing) == 0, missing


def run_preflight(
    config: Dict[str, Any],
    required_execs: List[str],
    required_fields: List[str],
    secret_keys: Optional[Set[str]] = None,
    which_fn: Optional[Callable[[str], Optional[str]]] = None,
) -> Dict[str, Any]:
    """Execute preflight checks and return structured diagnostic results."""
    redacted_cfg = redact_secrets(config, secret_keys)

    # 1. Executable check
    execs_ok, missing_execs = check_executables(required_execs, which_fn)
    if not execs_ok:
        return {
            "status": "failure",
            "failure_type": "missing_executable",
            "message": f"Required executable(s) missing from PATH: {missing_execs}. Action: install required software or update PATH.",
            "missing_executables": missing_execs,
            "checked_executables": required_execs,
            "config": redacted_cfg,
        }

    # 2. Config fields check
    fields_ok, missing_fields = check_config_fields(config, required_fields)
    if not fields_ok:
        return {
            "status": "failure",
            "failure_type": "missing_config_field",
            "message": f"Required configuration field(s) missing or empty: {missing_fields}. Action: supply missing keys in configuration.",
            "missing_fields": missing_fields,
            "checked_fields": required_fields,
            "config": redacted_cfg,
        }

    return {
        "status": "pass",
        "message": "All required executables and configuration fields are verified.",
        "verified_executables": required_execs,
        "verified_fields": required_fields,
        "config": redacted_cfg,
    }


def run_failure_recovery_flow(
    invalid_config: Dict[str, Any],
    recovered_config: Dict[str, Any],
    required_execs: List[str],
    required_fields: List[str],
    which_fn: Optional[Callable[[str], Optional[str]]] = None,
) -> Dict[str, Any]:
    """Demonstrate failure on invalid input followed by complete recovery on corrected input."""
    step1_failure = run_preflight(
        config=invalid_config,
        required_execs=required_execs,
        required_fields=required_fields,
        which_fn=which_fn,
    )
    step2_recovery = run_preflight(
        config=recovered_config,
        required_execs=required_execs,
        required_fields=required_fields,
        which_fn=which_fn,
    )
    return {
        "scenario": "failure_and_recovery_demonstration",
        "initial_attempt": {
            "result": step1_failure,
            "diagnosed_error": step1_failure.get("message"),
        },
        "recovery_attempt": {
            "result": step2_recovery,
            "recovered": step2_recovery.get("status") == "pass",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Local environment preflight with actionable error diagnostics and recovery."
    )
    parser.add_argument("--config", help="JSON string or file path with local configuration")
    parser.add_argument(
        "--required-execs",
        nargs="*",
        default=["python3"],
        help="List of executables required in PATH (default: python3)",
    )
    parser.add_argument(
        "--required-fields",
        nargs="*",
        default=["model_path", "runtime_port"],
        help="List of required config keys (default: model_path runtime_port)",
    )
    parser.add_argument(
        "--demo-recovery",
        action="store_true",
        help="Execute simulated failure and recovery flow",
    )

    args = parser.parse_args()

    if args.demo_recovery:
        invalid_cfg = {"runtime_port": 8080, "auth_token": "secret_demo_token_123"}  # missing model_path
        valid_cfg = {
            "model_path": "./models/phi4-mini.gguf",
            "runtime_port": 8080,
            "auth_token": "secret_demo_token_123",
        }
        res = run_failure_recovery_flow(
            invalid_config=invalid_cfg,
            recovered_config=valid_cfg,
            required_execs=args.required_execs,
            required_fields=args.required_fields,
        )
        print(json.dumps(res, indent=2))
        sys.exit(0)

    raw_config = {}
    if args.config:
        if os.path.exists(args.config):
            with open(args.config, "r", encoding="utf-8") as f:
                raw_config = json.load(f)
        else:
            raw_config = json.loads(args.config)

    result = run_preflight(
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
