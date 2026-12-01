"""R04-T040: token-budget preflight (local, deterministic).

TEACHING APPROXIMATION: tokens here are whitespace-separated words.
This is NOT the model's real tokenizer; real tokenizers split text into
sub-word pieces, so real token counts will differ.
"""

TOKENIZER_LABEL = "whitespace words (teaching approximation, not the model's real tokenizer)"


def tokenize(text):
    """Direct implementation: scan characters and collect non-whitespace runs."""
    tokens, current = [], []
    for ch in text:
        if ch.isspace():
            if current:
                tokens.append("".join(current))
                current = []
        else:
            current.append(ch)
    if current:
        tokens.append("".join(current))
    return tokens


def preflight(text, budget):
    """Check prompt length against a token budget and report what is kept."""
    if budget < 0:
        raise ValueError("budget must not be negative")
    tokens = tokenize(text)
    retained = tokens[:budget]
    removed = tokens[budget:]
    return {
        "tokenizer": TOKENIZER_LABEL,
        "budget": budget,
        "total_tokens": len(tokens),
        "retained": retained,
        "removed_count": len(removed),
        "truncated": len(removed) > 0,
    }


if __name__ == "__main__":
    print(preflight("one two three four", 3))
