"""Tests for the bounded conversation memory example (R04-T052).

Uses only the Python standard library (unittest) and small local
fixtures - no external services or credentials required.
"""

import unittest

from example import BoundedConversationMemory, ConversationRecord


# Small local fixture: four conversation turns, labeled A-D, used across
# several tests so the "retain the last N, in order" behavior is easy to
# follow.
FIXTURE_TURNS = [
    ("user", "A"),
    ("assistant", "B"),
    ("user", "C"),
    ("assistant", "D"),
]


class BoundedConversationMemoryRetentionTests(unittest.TestCase):
    def test_retains_last_three_of_four_in_arrival_order(self) -> None:
        memory = BoundedConversationMemory(max_size=3)
        for role, content in FIXTURE_TURNS:
            memory.add(role, content)

        contents = [record.content for record in memory.get_records()]

        # Boundary case from the issue: adding A, B, C, D must retain
        # B, C, D (the oldest record, A, is evicted first).
        self.assertEqual(contents, ["B", "C", "D"])

        # A deliberately wrong expectation (e.g. ["A", "B", "C"], which
        # would mean eviction removed the newest record instead of the
        # oldest one) is caught by this assertion failing: the fixture
        # only passes when FIFO order is honored.
        self.assertNotEqual(contents, ["A", "B", "C"])

    def test_adding_fewer_than_max_size_keeps_everything(self) -> None:
        memory = BoundedConversationMemory(max_size=3)
        memory.add("user", "A")
        memory.add("assistant", "B")

        contents = [record.content for record in memory.get_records()]
        self.assertEqual(contents, ["A", "B"])
        self.assertEqual(len(memory), 2)

    def test_empty_memory_returns_empty_list(self) -> None:
        memory = BoundedConversationMemory(max_size=3)
        self.assertEqual(memory.get_records(), [])
        self.assertEqual(len(memory), 0)

    def test_exactly_max_size_records_are_all_kept(self) -> None:
        memory = BoundedConversationMemory(max_size=3)
        for role, content in FIXTURE_TURNS[:3]:  # A, B, C
            memory.add(role, content)

        contents = [record.content for record in memory.get_records()]
        self.assertEqual(contents, ["A", "B", "C"])


class BoundedConversationMemoryCopySemanticsTests(unittest.TestCase):
    def test_mutating_returned_list_does_not_alter_stored_memory(self) -> None:
        memory = BoundedConversationMemory(max_size=3)
        for role, content in FIXTURE_TURNS[:2]:  # A, B
            memory.add(role, content)

        records = memory.get_records()
        records.append(ConversationRecord(role="user", content="INJECTED"))
        records.clear()

        # The mutations above must not be visible in the memory itself.
        contents = [record.content for record in memory.get_records()]
        self.assertEqual(contents, ["A", "B"])

    def test_get_records_returns_a_new_list_each_call(self) -> None:
        memory = BoundedConversationMemory(max_size=3)
        memory.add("user", "A")

        first_call = memory.get_records()
        second_call = memory.get_records()

        self.assertEqual(first_call, second_call)
        self.assertIsNot(first_call, second_call)


class BoundedConversationMemoryInvalidInputTests(unittest.TestCase):
    def test_max_size_of_zero_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            BoundedConversationMemory(max_size=0)

    def test_negative_max_size_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            BoundedConversationMemory(max_size=-1)

    def test_empty_role_is_rejected(self) -> None:
        memory = BoundedConversationMemory(max_size=3)
        with self.assertRaises(ValueError):
            memory.add("", "some content")


if __name__ == "__main__":
    unittest.main()
