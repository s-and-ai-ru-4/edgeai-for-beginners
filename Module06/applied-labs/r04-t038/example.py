"""Bounded conversation memory and controlled evaluation experiment for R04-T038.

This is a local memory-retention contract fixture; it does not evaluate
real-world model accuracy, tokenizers, or live MCP servers.
"""

from __future__ import annotations

import copy
import json
from collections import deque
from typing import Any


class BoundedConversationMemory:
    """Stores at most `max_records` conversation entries in arrival order."""

    def __init__(self, max_records: int = 3) -> None:
        if isinstance(max_records, bool) or not isinstance(max_records, int) or max_records < 1:
            raise ValueError("max_records must be an integer >= 1")
        self.max_records = max_records
        self._records: deque[Any] = deque(maxlen=max_records)
        self.total_added = 0

    def add(self, record: Any) -> None:
        """Append a conversation record, evicting the oldest if at capacity."""
        if record is None or record == "":
            raise ValueError("record must be non-empty")
        self._records.append(copy.deepcopy(record))
        self.total_added += 1

    def records(self) -> list[Any]:
        """Return a defensive copy of stored records in arrival order."""
        return [copy.deepcopy(item) for item in self._records]


def run_controlled_experiment(
    input_records: list[str] | None = None,
    capacities: tuple[int, int, int] = (2, 3, 5),
) -> list[dict[str, Any]]:
    """Compare three bounded-memory configurations on a controlled input sequence."""
    sequence = (
        [f"R{i}" for i in range(1, 11)] if input_records is None else input_records
    )
    results: list[dict[str, Any]] = []

    for cap in capacities:
        mem = BoundedConversationMemory(max_records=cap)
        for item in sequence:
            mem.add(item)
        snapshot = mem.records()
        # Verify caller mutation does not affect internal state
        snapshot.append("CALLER_MUTATION")
        after_mutation = mem.records()

        retained = len(after_mutation)
        evicted = mem.total_added - retained
        results.append(
            {
                "max_records": cap,
                "total_added": mem.total_added,
                "retained_count": retained,
                "evicted_count": evicted,
                "retention_ratio": round(retained / mem.total_added, 2) if mem.total_added else 0.0,
                "retained_records": after_mutation,
                "copy_isolation_verified": "CALLER_MUTATION" not in after_mutation,
            }
        )

    return results


def main() -> None:
    """Run the A,B,C,D contract check and the 3-configuration comparison."""
    mem = BoundedConversationMemory(max_records=3)
    for rec in ("A", "B", "C", "D"):
        mem.add(rec)
    returned = mem.records()
    returned.clear()

    output = {
        "contract_fixture": {
            "inputs": ["A", "B", "C", "D"],
            "retained_after_caller_mutation": mem.records(),
        },
        "experiment_comparison": run_controlled_experiment(),
        "trade_off_note": (
            "Smaller max_records bounds stored history and increases eviction rate; "
            "larger max_records preserves more arrival-order turns at higher memory cost. "
            "No real-world model accuracy is claimed."
        ),
        "simulation_mode": True,
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
