#!/usr/bin/env python3
"""Read-only environment preflight for Foundry Local setup (R04-T046).

Extends Module08/01.FoundryLocalSetup.md with a standard-library-only preflight
checker that validates:
1. Explicitly listed executables (via a read-only fixture registry or an
   explicit search path using `shutil.which`, never installing tools).
2. Explicitly listed local configuration fields (never contacting endpoints).
3. Strict secret redaction so secret values are never printed in output, logs,
   or error messages.

This module performs no installations, makes no network requests, and writes no
external state.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Set

REDACTED_VALUE = "<REDACTED>"
SECRET_FIELD_MARKERS = ("KEY", "TOKEN", "SECRET", "PASSWORD", "CREDENTIAL")

WORKED_FIXTURE: Dict[str, Any] = {
    "required_executables": ["foundry", "python"],
    "available_executables": {
        "foundry": "/mock/bin/foundry",
        "python": "/mock/bin/python3",
    },
    "required_config_fields": ["MODEL", "BASE_URL", "API_KEY"],
    "secret_fields": ["API_KEY", "AZURE_OPENAI_API_KEY"],
    "config": {
        "MODEL": "phi-4-mini",
        "BASE_URL": "http://localhost:8000",
        "API_KEY": "canary-secret-value-9482",
    },
}


def _validate_string_list(values: Any, field_name: str) -> List[str]:
    """Validate an explicit list of non-empty strings without duplicates."""
    if not isinstance(values, list):
        raise ValueError(f"{field_name} must be a list of non-empty strings.")
    result: List[str] = []
    seen: Set[str] = set()
    for item in values:
        if not isinstance(item, str) or not item.strip() or item.strip() != item:
            raise ValueError(
                f"{field_name} entries must be non-empty strings without surrounding whitespace: {item!r}."
            )
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def is_sensitive_field(field_name: str, explicit_secret_fields: Iterable[str] = ()) -> bool:
    """Return True if a configuration key must be redacted in all outputs."""
    upper = field_name.upper()
    explicit_upper = {item.upper() for item in explicit_secret_fields}
    if upper in explicit_upper:
        return True
    return any(marker in upper for marker in SECRET_FIELD_MARKERS)


def _format_config_value(
    field_name: str,
    raw_value: Any,
    sensitive: bool,
) -> Optional[str]:
    """Return safe display representation for a config value; never return secrets."""
    if raw_value is None:
        return None
    if isinstance(raw_value, str):
        if not raw_value.strip():
            return None
        return REDACTED_VALUE if sensitive else raw_value
    return REDACTED_VALUE if sensitive else str(raw_value)


def run_preflight(
    fixture: Mapping[str, Any],
    *,
    which_fn: Optional[Callable[[str], Optional[str]]] = None,
) -> Dict[str, Any]:
    """Run a strictly read-only preflight check against `fixture`.

    Does not execute installers, invoke subprocesses, or contact network services.
    """
    if not isinstance(fixture, Mapping):
        raise ValueError("fixture must be a JSON object / mapping.")

    required_executables = _validate_string_list(
        fixture.get("required_executables", []), "required_executables"
    )
    required_config_fields = _validate_string_list(
        fixture.get("required_config_fields", []), "required_config_fields"
    )
    explicit_secret_fields = _validate_string_list(
        fixture.get("secret_fields", []), "secret_fields"
    )

    config_raw = fixture.get("config")
    if not isinstance(config_raw, Mapping):
        raise ValueError("config must be a mapping of field names to values.")

    available_executables = fixture.get("available_executables")
    search_path = fixture.get("executable_search_path")
    if available_executables is not None and not isinstance(available_executables, Mapping):
        raise ValueError("available_executables must be a mapping when provided.")
    if search_path is not None and not isinstance(search_path, str):
        raise ValueError("executable_search_path must be a string when provided.")

    def resolve_executable(name: str) -> Optional[str]:
        if which_fn is not None:
            return which_fn(name)
        if available_executables is not None:
            loc = available_executables.get(name)
            return str(loc) if isinstance(loc, str) and loc.strip() else None
        if search_path is not None:
            return shutil.which(name, path=search_path)
        return None

    executable_reports: List[Dict[str, Any]] = []
    config_reports: List[Dict[str, Any]] = []
    failures: List[Dict[str, str]] = []
    missing_executables: List[str] = []
    missing_config_fields: List[str] = []

    for exe_name in required_executables:
        location = resolve_executable(exe_name)
        found = location is not None
        executable_reports.append(
            {
                "name": exe_name,
                "found": found,
                "location": location,
            }
        )
        if not found:
            missing_executables.append(exe_name)
            failures.append(
                {
                    "category": "missing_executable",
                    "code": "MISSING_EXECUTABLE",
                    "target": exe_name,
                    "message": (
                        f"Required executable '{exe_name}' was not found on the configured search path."
                    ),
                    "action": (
                        f"Install '{exe_name}' or verify its directory is on PATH "
                        "(read-only check; no installer was executed)."
                    ),
                }
            )

    for field_name in required_config_fields:
        sensitive = is_sensitive_field(field_name, explicit_secret_fields)
        key_exists = field_name in config_raw
        raw_value = config_raw.get(field_name) if key_exists else None
        safe_display = _format_config_value(field_name, raw_value, sensitive)
        present = safe_display is not None

        config_reports.append(
            {
                "name": field_name,
                "present": present,
                "sensitive": sensitive,
                "value": safe_display if present else None,
            }
        )
        if not present:
            missing_config_fields.append(field_name)
            state_detail = "missing from config" if not key_exists else "blank or unset"
            failures.append(
                {
                    "category": "missing_config_field",
                    "code": "MISSING_CONFIG_FIELD",
                    "target": field_name,
                    "message": f"Required configuration field '{field_name}' is {state_detail}.",
                    "action": (
                        f"Set a non-empty '{field_name}' value in local configuration "
                        "before launching Foundry Local samples."
                    ),
                }
            )

    status = "ok" if not failures else "failed"
    return {
        "status": status,
        "read_only": True,
        "install_attempted": False,
        "network_contacted": False,
        "executables": executable_reports,
        "config_fields": config_reports,
        "missing_executables": missing_executables,
        "missing_config_fields": missing_config_fields,
        "failures": failures,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only Foundry Local installation and configuration preflight."
    )
    parser.add_argument(
        "--fixture",
        type=Path,
        default=None,
        help="Optional path to a JSON preflight fixture file. Defaults to the worked fixture.",
    )
    parser.add_argument(
        "--worked",
        action="store_true",
        help="Run the published worked input-to-output example fixture.",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        if args.fixture is not None:
            fixture = json.loads(args.fixture.read_text(encoding="utf-8"))
        else:
            fixture = WORKED_FIXTURE

        report = run_preflight(fixture)
        print(json.dumps(report, indent=2))
        return 0 if report["status"] == "ok" else 2
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(
            json.dumps(
                {
                    "status": "error",
                    "error_code": "INVALID_FIXTURE",
                    "message": str(exc),
                },
                indent=2,
            ),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
