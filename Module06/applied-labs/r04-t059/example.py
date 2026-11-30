"""Capability negotiation and pre-dispatch gating with controlled evaluation experiment."""

import argparse
import json
import os
import sys
import time
from typing import Any, Dict, List, Optional, Set, Tuple


def negotiate_capabilities(
    client_caps: Set[str],
    server_caps: Set[str],
) -> Set[str]:
    """Perform deterministic intersection of client and server advertised capabilities."""
    return set(client_caps).intersection(set(server_caps))


def dispatch_invocation(
    requested_capability: str,
    negotiated_caps: Set[str],
    payload: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Gate capability execution; reject unnegotiated capabilities before dispatch."""
    if requested_capability not in negotiated_caps:
        return {
            "status": "rejected",
            "capability": requested_capability,
            "dispatched": False,
            "error": (
                f"Capability '{requested_capability}' was not negotiated. "
                f"Active negotiated capabilities: {sorted(list(negotiated_caps))}."
            ),
        }

    return {
        "status": "dispatched",
        "capability": requested_capability,
        "dispatched": True,
        "result": f"Dispatched '{requested_capability}' execution successfully.",
        "payload": payload or {},
    }


def run_controlled_experiment() -> Dict[str, Any]:
    """Compare three controlled capability configurations on correctness, gating accuracy, and trade-offs."""
    configurations = [
        {
            "config_id": "config_1_minimal",
            "name": "Minimal Homogeneous",
            "client_caps": ["tools"],
            "server_caps": ["tools"],
            "test_invocations": ["tools", "resources", "prompts"],
        },
        {
            "config_id": "config_2_canonical",
            "name": "Canonical Heterogeneous (Lesson Contract)",
            "client_caps": ["tools", "resources"],
            "server_caps": ["tools", "prompts"],
            "test_invocations": ["tools", "resources", "prompts"],
        },
        {
            "config_id": "config_3_extended",
            "name": "Extended Multi-Capability",
            "client_caps": ["tools", "resources", "prompts", "logging"],
            "server_caps": ["tools", "resources", "prompts", "context"],
            "test_invocations": ["tools", "resources", "prompts", "logging", "context", "auth"],
        },
    ]

    experiment_results = []

    for cfg in configurations:
        client_set = set(cfg["client_caps"])
        server_set = set(cfg["server_caps"])

        t0 = time.perf_counter()
        negotiated = negotiate_capabilities(client_set, server_set)
        t_negotiate_us = (time.perf_counter() - t0) * 1e6

        dispatched_count = 0
        rejected_count = 0
        dispatch_log = []

        for call in cfg["test_invocations"]:
            res = dispatch_invocation(call, negotiated)
            dispatch_log.append(res)
            if res["dispatched"]:
                dispatched_count += 1
            else:
                rejected_count += 1

        # Gating accuracy: 100% of non-negotiated calls rejected before dispatch
        unnegotiated_calls = [c for c in cfg["test_invocations"] if c not in negotiated]
        correctly_rejected = sum(1 for r in dispatch_log if not r["dispatched"] and r["capability"] in unnegotiated_calls)
        gating_accuracy_pct = (correctly_rejected / len(unnegotiated_calls) * 100.0) if unnegotiated_calls else 100.0

        experiment_results.append({
            "config_id": cfg["config_id"],
            "name": cfg["name"],
            "client_capabilities": sorted(list(client_set)),
            "server_capabilities": sorted(list(server_set)),
            "negotiated_capabilities": sorted(list(negotiated)),
            "negotiated_cardinality": len(negotiated),
            "total_calls_tested": len(cfg["test_invocations"]),
            "dispatched_count": dispatched_count,
            "rejected_count": rejected_count,
            "gating_accuracy_pct": gating_accuracy_pct,
            "negotiation_time_microseconds": round(t_negotiate_us, 3),
        })

    return {
        "experiment": "capability_negotiation_controlled_evaluation",
        "configurations_evaluated": len(configurations),
        "results": experiment_results,
        "trade_off_analysis": (
            "Observation: Config 1 and Config 2 both produce a minimal negotiated set of cardinality 1 (tools), "
            "successfully rejecting unnegotiated calls (resources, prompts) with 100% gating precision. "
            "Config 3 increases client-server functional overlap (cardinality 3), permitting tools, resources, "
            "and prompts while strictly isolating unshared capabilities (logging, context, auth). "
            "Pre-dispatch validation overhead remains negligible across all synthetic sizes."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Capability negotiation and pre-dispatch isolation gating."
    )
    parser.add_argument(
        "--client-caps",
        nargs="*",
        default=["tools", "resources"],
        help="Client advertised capabilities (default: tools resources)",
    )
    parser.add_argument(
        "--server-caps",
        nargs="*",
        default=["tools", "prompts"],
        help="Server advertised capabilities (default: tools prompts)",
    )
    parser.add_argument(
        "--call",
        help="Capability invocation to dispatch (e.g. tools or resources)",
    )
    parser.add_argument(
        "--experiment",
        action="store_true",
        help="Run controlled evaluation comparing three configurations",
    )

    args = parser.parse_args()

    if args.experiment:
        exp_res = run_controlled_experiment()
        print(json.dumps(exp_res, indent=2))
        sys.exit(0)

    negotiated = negotiate_capabilities(set(args.client_caps), set(args.server_caps))

    call_to_test = args.call or "resources"
    dispatch_res = dispatch_invocation(call_to_test, negotiated)

    summary = {
        "client_capabilities": sorted(list(args.client_caps)),
        "server_capabilities": sorted(list(args.server_caps)),
        "negotiated_capabilities": sorted(list(negotiated)),
        "invocation_attempt": dispatch_res,
    }

    print(json.dumps(summary, indent=2))
    if not dispatch_res["dispatched"]:
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
