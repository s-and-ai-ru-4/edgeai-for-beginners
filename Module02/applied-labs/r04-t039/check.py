"""Evidence runner.  Run from repo root:
    python3 Module02/applied-labs/r04-t039/check.py          # should exit 0
    python3 Module02/applied-labs/r04-t039/check.py --break  # deliberate wrong result, exits non-zero
Writes inputs, expected vs actual, and tool versions to work/R04-T039/.
"""
import json, os, platform, sys

sys.path.insert(0, os.path.dirname(__file__))
from example import quantize, dequantize, reconstruction_error

broken = "--break" in sys.argv

# ── Normal fixture ────────────────────────────────────────────────────
values, scale = [-1, 0, 1], 0.1
expected_quantized = [-10, 0, 10] if not broken else [-10, 0, 11]  # wrong on purpose
actual_q = quantize(values, scale)
actual_deq = dequantize(actual_q, scale)
actual_err = reconstruction_error(values, actual_deq)

# ── Clipping fixture ─────────────────────────────────────────────────
clip_q = quantize([20], scale)
clip_deq = dequantize(clip_q, scale)
clip_err = reconstruction_error([20], clip_deq)

# ── Write evidence ────────────────────────────────────────────────────
out = os.path.join("work", "R04-T039")
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "evidence_broken.json" if broken else "evidence.json"), "w") as f:
    json.dump({
        "input": {"values": values, "scale": scale},
        "expected_quantized": expected_quantized,
        "actual_quantized": actual_q,
        "actual_reconstructed": actual_deq,
        "actual_errors": actual_err,
        "clipping": {
            "input": 20,
            "quantized": clip_q,
            "reconstructed": clip_deq,
            "error": clip_err,
        },
        "tool_versions": {"python": platform.python_version()},
    }, f, indent=2)

# ── Assertions ────────────────────────────────────────────────────────
assert actual_q == expected_quantized, f"{actual_q} != {expected_quantized}"
assert actual_deq == [-1.0, 0.0, 1.0], f"reconstruction: {actual_deq}"
assert actual_err == [0.0, 0.0, 0.0], f"errors: {actual_err}"
assert clip_q == [127], f"clip: {clip_q}"
print("OK")
