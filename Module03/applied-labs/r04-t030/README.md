# Local prompt-budget preflight

This example shows one small part of an SLM preflight: measure an input against
a configured token budget, retain a deterministic prefix, and report whether
and how much was removed. It uses only Python 3's standard library and runs
locally; it does not download or invoke a model.

The whitespace tokenizer is a **teaching approximation**, not the tokenizer
used by any real model. It treats each whitespace-separated item as one token.
Real tokenizers may split or combine text differently, and a real request may
also need to budget system instructions, templates, special tokens, and output.
This fixture does not estimate model memory, latency, hardware capability,
cloud-service behavior, or model quality.

## Run it

Prerequisite: Python 3. Run these commands from the repository root.

```bash
python3 Module03/applied-labs/r04-t030/example.py --prompt "one two three four" --budget 3
```

Expected output:

```json
{
  "budget": 3,
  "input_token_count": 4,
  "retained_tokens": [
    "one",
    "two",
    "three"
  ],
  "retained_token_count": 3,
  "truncated": true,
  "removed_token_count": 1
}
```

An empty prompt retains nothing:

```bash
python3 Module03/applied-labs/r04-t030/example.py --prompt "" --budget 3
```

The output reports `input_token_count: 0`, `retained_tokens: []`,
`retained_token_count: 0`, `truncated: false`, and
`removed_token_count: 0`.

A negative budget is rejected with a non-zero exit status:

```bash
python3 Module03/applied-labs/r04-t030/example.py --prompt "one" --budget -1
```

The CLI exits with status 2 and reports `budget must be non-negative`.

## Applied questions

1. **Predict the output:** What happens to `"one two three four"` with a
   budget of 3? **Answer:** the retained list is `["one", "two", "three"]`,
   `truncated` is `true`, and `removed_token_count` is 1. The fixture splits
   into four whitespace tokens and keeps the first three. **Executable check:**
   `test_preflight_retains_prefix_and_reports_truncation`.
2. **Diagnose the failure:** Why does a budget of -1 fail instead of retaining
   an unexpected slice of the input? **Answer:** the preflight rejects negative
   budgets with `ValueError`; the CLI reports the error and exits non-zero.
   **Executable check:** `test_preflight_rejects_negative_budget` and
   `test_cli_rejects_negative_budget`.
3. **Choose a boundary policy:** At the budget boundary, should this fixture
   keep the beginning or end of the prompt? **Answer:** it keeps the prefix,
   preserving the earliest input and reporting the removed suffix explicitly.
   This is a deliberately simple policy, not a universal model-serving rule.
   **Executable check:** `test_preflight_retains_prefix_and_reports_truncation`.

Run all checks from the repository root:

```bash
python3 -m unittest discover -s Module03/applied-labs/r04-t030 -p "test_*.py"
```
