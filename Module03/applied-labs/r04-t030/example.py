"""Local prompt-budget example using whitespace tokens as a teaching approximation."""

import argparse
import json
from typing import Dict, List, Union


def preflight(prompt: str, budget: int) -> Dict[str, Union[bool, int, List[str]]]:
    """Keep the first `budget` whitespace-delimited items and report truncation."""
    if budget < 0:
        raise ValueError("budget must be non-negative")

    tokens = prompt.split()
    retained_tokens = tokens[:budget]
    removed_token_count = len(tokens) - len(retained_tokens)
    return {
        "budget": budget,
        "input_token_count": len(tokens),
        "retained_tokens": retained_tokens,
        "retained_token_count": len(retained_tokens),
        "truncated": removed_token_count > 0,
        "removed_token_count": removed_token_count,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Demonstrate prompt budgeting with whitespace tokens "
            "(a teaching approximation, not a model tokenizer)."
        )
    )
    parser.add_argument("--prompt", required=True, help="Prompt text; an empty string is allowed")
    parser.add_argument("--budget", required=True, type=int, help="Maximum retained token count")
    args = parser.parse_args()

    try:
        result = preflight(args.prompt, args.budget)
    except ValueError as error:
        parser.error(str(error))

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
