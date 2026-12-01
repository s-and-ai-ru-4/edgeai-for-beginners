"""Evidence runner. Run from repo root:
    python3 Module01/applied-labs/r04-t040/check.py          # should exit 0
    python3 Module01/applied-labs/r04-t040/check.py --break  # deliberate wrong result, exits non-zero
Writes inputs, expected vs actual, and tool versions to work/R04-T040/.
"""
import json, os, platform, sys

sys.path.insert(0, os.path.dirname(__file__))
from example import preflight

broken = "--break" in sys.argv
text, budget = "one two three four", 3
expected_retained = ["one", "two", "three"] if not broken else ["one", "two"]  # wrong on purpose
actual = preflight(text, budget)

out = os.path.join("work", "R04-T040")
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "evidence_broken.json" if broken else "evidence.json"), "w") as f:
    json.dump({
        "input": {"text": text, "budget": budget},
        "expected_retained": expected_retained,
        "actual_retained": actual["retained"],
        "tool_versions": {"python": platform.python_version()},
    }, f, indent=2)

assert actual["retained"] == expected_retained, f"{actual['retained']} != {expected_retained}"
assert actual["removed_count"] == 1
print("OK")
