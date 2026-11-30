# R04-T052: Bounded Conversation Memory

**Task:** R04-T052 (1 of 5) — boundary-case lesson extension
**Lesson extended:** [Module06/03.IntroduceMCP.md](../../03.IntroduceMCP.md), Section 03 - Model Context Protocol (MCP) Integration
**Student:** Rehan Hussain (2601010282)

## What this adds

The lesson describes how an MCP client (such as the Phi-4 mini client walked
through in Section 03) exchanges messages with tools and a language model.
In a real client, the conversation history passed back to the model has to
stay a manageable size — you cannot keep every turn forever. This lab adds a
small, dependency-free example of one way to do that: a **bounded
conversation memory** that keeps only the most recent records.

## Behavior

`BoundedConversationMemory(max_size=3)`:

- Stores conversation records (`role`, `content`) **in arrival order**.
- Once more than `max_size` records have been added, the **oldest** record
  is discarded first — a first-in, first-out (FIFO) eviction policy.
- `get_records()` returns a **copy** of the stored records. Mutating the
  returned list (appending, clearing, reordering) never changes what is
  actually stored in memory.

### Boundary case (from the task)

Adding records `A`, `B`, `C`, `D` to a memory with `max_size=3`:

```
add(A) -> [A]
add(B) -> [A, B]
add(C) -> [A, B, C]
add(D) -> [B, C, D]   # A is evicted; order B, C, D is preserved
```

### Invalid cases

- `BoundedConversationMemory(max_size=0)` or a negative `max_size` raises
  `ValueError` — a memory must be able to hold at least one record.
- `memory.add(role="", content=...)` raises `ValueError` — every record
  needs a non-empty role.

## Scope and limitations

This example is intentionally minimal and runs entirely on the Python
standard library. It makes **no claims** about specific hardware, cloud
services, or model performance — it only demonstrates a retention and
copy-semantics policy that an MCP client could use for its conversation
history, independent of which model or transport is behind it.

## Files

- `example.py` — the `BoundedConversationMemory` implementation and a
  small runnable demo (`python3 example.py`).
- `test_example.py` — unit tests covering the retention boundary (adding
  a 4th record evicts the 1st), the copy semantics of `get_records()`,
  and invalid inputs.

## Running the checks

From this directory:

```bash
python3 -m unittest discover
```

Or from the repository root:

```bash
python3 -m unittest discover -s Module06/applied-labs/r04-t052
```

All tests should pass. The retention test is written so that a wrong
implementation (for example, one that evicts the *newest* record instead
of the oldest, or that returns the first three records `A, B, C` instead
of the last three `B, C, D`) would make `test_retains_last_three_of_four_in_arrival_order`
fail.
