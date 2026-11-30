"""Bounded conversation memory example (R04-T052).

Extends "Section 03 - Model Context Protocol (MCP) Integration"
(Module06/03.IntroduceMCP.md) with a small, self-contained example of a
fixed-size conversation memory that an MCP client could use to keep only
the most recent turns of a conversation in context.

This module has no external dependencies and makes no claims about
hardware, cloud services, or model performance - it only demonstrates a
bounded, FIFO (first-in, first-out) retention policy.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Deque, List


@dataclass(frozen=True)
class ConversationRecord:
    """A single, immutable turn in a conversation."""

    role: str
    content: str


class BoundedConversationMemory:
    """Keeps at most `max_size` conversation records, in arrival order.

    When a new record would push the memory past `max_size`, the oldest
    stored record is discarded first (FIFO eviction). This keeps the
    memory bounded in size regardless of how many records are added.
    """

    def __init__(self, max_size: int = 3) -> None:
        if max_size < 1:
            raise ValueError("max_size must be at least 1")
        self._max_size = max_size
        self._records: Deque[ConversationRecord] = deque(maxlen=max_size)

    @property
    def max_size(self) -> int:
        return self._max_size

    def add(self, role: str, content: str) -> None:
        """Append a record, evicting the oldest one if memory is full.

        Raises:
            ValueError: if `role` is empty.
        """
        if not role:
            raise ValueError("role must be a non-empty string")
        self._records.append(ConversationRecord(role=role, content=content))

    def get_records(self) -> List[ConversationRecord]:
        """Return a copy of the stored records, oldest first.

        The returned list is a fresh copy: mutating it (appending,
        removing, or reordering items) never changes what is stored in
        memory. Each `ConversationRecord` is itself immutable (frozen),
        so there is no way for a caller to reach back in and edit a
        stored record either.
        """
        return list(self._records)

    def __len__(self) -> int:
        return len(self._records)


def _demo() -> None:
    """Small runnable demonstration of the boundary behavior."""
    memory = BoundedConversationMemory(max_size=3)

    for role, content in [
        ("user", "A: what is MCP?"),
        ("assistant", "B: a protocol for connecting AI apps to tools."),
        ("user", "C: does it work with small models?"),
        ("assistant", "D: yes, SLMs can use MCP tools too."),
    ]:
        memory.add(role, content)

    records = memory.get_records()
    print("Stored records after adding A, B, C, D (max_size=3):")
    for record in records:
        print(f"  {record.role}: {record.content}")

    # Mutating the returned list must not affect stored memory.
    records.clear()
    print(f"Memory size after clearing the returned copy: {len(memory)}")


if __name__ == "__main__":
    _demo()
